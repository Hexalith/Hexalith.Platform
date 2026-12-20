namespace Hexalith.Platform.Composition;

using System.Runtime.InteropServices;
using Hexalith.EventStore.Contracts.Identity;
using Hexalith.Platform.Works.Runtime;
using Microsoft.Win32.SafeHandles;

/// <summary>
/// Offline, single-writer rehearsal only. The file contains a random inert marker.
/// Neither a token parser nor a source of authenticated claims or gateway decisions.
/// </summary>
internal sealed class WorksRegistryAccess : IDisposable
{
    internal sealed record Enrollment(string Issuer, Guid RealmInstance, string Subject, string Tenant,
        long Revision, bool Approved, bool Ready, bool Revoked = false);

    internal sealed record Grant(Enrollment Enrollment, string Audience, string Client, string[] Surfaces,
        string[] Domains, string[] Permissions, DateTimeOffset NotBefore, DateTimeOffset Expires,
        Guid Login, int Rotation);

    internal sealed record Request(string Tenant, string Domain, string Action, bool Parentless = false,
        bool CorrespondingStatus = false, bool AuthorizedStream = false, string Origin = "ui", string? AggregateId = null);

    internal const string Refusal = "Registry access unavailable.";
    internal const string CleanupFailure = "Registry access cleanup could not be verified.";
    private const string Timeout = "Registry readiness or renewal timed out.";
    private static readonly string[] Domains = ["work", "work-tree"];
    private static readonly string[] Permissions = ["CreateWorkItem", "AssignWorkItem", "ClaimWorkItem", "RequestChild", "StreamRead"];
    private readonly HashSet<Guid> _logins = [];
    private readonly string _tenant;
    private readonly string _subject;
    private readonly string _path;
    private readonly SafeFileHandle _directory;
    private readonly Func<CancellationToken, Task<Enrollment>> _current;
    private readonly TimeSpan _timeout;
    private Grant? _active;
    private byte[]? _marker;
    private SafeFileHandle? _owned;

    internal static bool IsRegistryTenant(string? value) =>
        TenantCanonicalizer.TryCanonicalize(value, out string canonical) && canonical == value
        && canonical.StartsWith("sdk415-tree-", StringComparison.Ordinal);

    internal WorksRegistryAccess(string tenant, string subject, string path, string source, string evidence,
        Func<CancellationToken, Task<Enrollment>> current, TimeSpan? timeout = null)
    {
        _timeout = timeout ?? TimeSpan.FromSeconds(30);
        try
        {
            if (!OperatingSystem.IsLinux() || !IsRegistryTenant(tenant) || string.IsNullOrWhiteSpace(subject)
                || _timeout <= TimeSpan.Zero || _timeout > TimeSpan.FromSeconds(30)
                || !PhysicalSyntax(path) || Path.GetFileName(path).Length == 0)
                throw Denied();
            foreach (string excluded in new[] { source, evidence })
            {
                if (!PhysicalSyntax(excluded) || path == excluded || path.StartsWith(excluded.TrimEnd('/') + "/", StringComparison.Ordinal))
                    throw Denied();
                using var root = OpenDirectory(excluded);
            }
            _tenant = tenant;
            _subject = subject;
            _path = path;
            _current = current;
            _directory = OpenDirectory(Path.GetDirectoryName(path)!);
        }
        catch (Exception) { throw Denied(); }
    }

    /// <summary>Wait for this start's readiness, then perform a fresh login or one rotating renewal.</summary>
    internal Task RenewAsync(Func<Enrollment, CancellationToken, Task<Grant>> obtain, CancellationToken cancellation,
        Action? beforeReplace = null) =>
        GuardAsync(async token =>
        {
            Grant? previous = _active;
            _active = null;
            Enrollment current = await CurrentAsync(token).ConfigureAwait(false);
            Grant next = await obtain(current, token).WaitAsync(token).ConfigureAwait(false);
            Validate(next, current);
            if (next.Login == Guid.Empty || (next.Rotation == 0 ? !_logins.Add(next.Login)
                : previous is null || previous.Enrollment != current || previous.Login != next.Login
                    || next.Rotation != checked(previous.Rotation + 1)))
                throw Denied();

            string target = Target();
            if (_marker is not null) RequireMarker(target, _marker, _owned!);
            byte[] replacement = System.Text.Encoding.ASCII.GetBytes(Guid.NewGuid().ToString("N"));
            string staging = target + "." + Guid.NewGuid().ToString("N");
            if (!OperatingSystem.IsLinux()) throw Denied();
            bool staged = false;
            SafeFileHandle? stagedFile = null;
            try
            {
                using (var file = new FileStream(staging, new FileStreamOptions
                {
                    Mode = FileMode.CreateNew, Access = FileAccess.Write, Share = FileShare.None,
                    UnixCreateMode = UnixFileMode.UserRead | UnixFileMode.UserWrite,
                }))
                {
                    staged = true;
                    file.Write(replacement);
                }
                beforeReplace?.Invoke();
                Validate(next, await CurrentAsync(token).ConfigureAwait(false));
                stagedFile = OpenAt(-100, staging, 0x200000 | 0x20000 | 0x80000);
                RequireMarker(staging, replacement, stagedFile);
                if (_marker is not null) RequireMarker(target, _marker, _owned!);
                token.ThrowIfCancellationRequested();
                File.Move(staging, Target(), overwrite: _marker is not null);
                staged = false;
                _marker = replacement;
                _owned?.Dispose();
                _owned = stagedFile;
                stagedFile = null;
                RequireMarker(target, replacement, _owned);
                _active = next;
            }
            finally
            {
                stagedFile?.Dispose();
                if (staged) File.Delete(staging);
            }
        }, cancellation);

    /// <summary>Check each submission, poll and individual page against a fresh observation.</summary>
    internal Task CheckAsync(Request request, CancellationToken cancellation) =>
        GuardAsync(async token =>
        {
            Grant grant = _active ?? throw Denied();
            Validate(grant, await CurrentAsync(token).ConfigureAwait(false));
            if (!ReferenceEquals(grant, _active)) throw Denied();
            RequireMarker(Target(), _marker!, _owned!);
            if (request.Tenant != _tenant || request.Origin != "ui" || !Domains.Contains(request.Domain)
                || !(request.Action switch
                {
                    "CreateWorkItem" => request.Domain == "work" && request.Parentless,
                    "AssignWorkItem" or "ClaimWorkItem" => request.Domain == "work",
                    "RequestChild" => request.Domain == WorksTrustedEffectPolicy.WorkTreeDomain
                        && request.AggregateId == WorksTrustedEffectPolicy.RegistryAggregateId,
                    "CommandStatus" => request.CorrespondingStatus,
                    "StreamRead" => request.AuthorizedStream,
                    _ => false,
                })) throw Denied();
        }, cancellation);

    private async Task<Enrollment> CurrentAsync(CancellationToken token)
    {
        Enrollment current = await _current(token).WaitAsync(token).ConfigureAwait(false);
        if (!current.Ready || !current.Approved || current.Revoked || current.Tenant != _tenant || current.Subject != _subject
            || current.RealmInstance == Guid.Empty || current.Revision <= 0
            || !Uri.TryCreate(current.Issuer, UriKind.Absolute, out Uri? issuer)
            || issuer.Scheme is not ("http" or "https") || !issuer.IsLoopback
            || current.Issuer != issuer.GetLeftPart(UriPartial.Authority) + "/realms/hexalith-local"
            || issuer.UserInfo.Length != 0) throw Denied();
        return current;
    }

    private static void Validate(Grant grant, Enrollment current)
    {
        DateTimeOffset now = DateTimeOffset.UtcNow;
        if (grant.Enrollment != current || grant.NotBefore > now || grant.Expires <= now
            || grant.Audience != PlatformRealmContract.GatewayUserAudience || grant.Client != PlatformRealmContract.RegistryUi
            || grant.Surfaces is not ["ui"] || !Exact(grant.Domains, Domains) || !Exact(grant.Permissions, Permissions))
            throw Denied();

        static bool Exact(string[] actual, string[] expected) => actual.Length == expected.Length
            && expected.All(item => actual.Contains(item, StringComparer.Ordinal));
    }

    private async Task GuardAsync(Func<CancellationToken, Task> action, CancellationToken cancellation)
    {
        using var deadline = CancellationTokenSource.CreateLinkedTokenSource(cancellation);
        deadline.CancelAfter(_timeout);
        try
        {
            deadline.Token.ThrowIfCancellationRequested();
            await action(deadline.Token).ConfigureAwait(false);
            deadline.Token.ThrowIfCancellationRequested();
        }
        catch (Exception)
        {
            _active = null;
            cancellation.ThrowIfCancellationRequested();
            throw deadline.IsCancellationRequested ? new TimeoutException(Timeout) : Denied();
        }
    }

    private static InvalidOperationException Denied() => new(Refusal);

    // All operations stay relative to a held no-follow parent. Recheck that the absolute
    // path still names that directory on each use, including publication after renewal.
    private string Target()
    {
        if (_directory.IsClosed) throw Denied();
        using var parent = OpenDirectory(Path.GetDirectoryName(_path)!);
        Status original = Inspect(_directory);
        Status current = Inspect(parent);
        if (original.Device != current.Device || original.Inode != current.Inode
            || current.Owner != EffectiveUser() || current.Mode != 0x41c0) throw Denied(); // S_IFDIR | 0700
        return HeldPath;
    }

    private string HeldPath => $"/proc/self/fd/{_directory.DangerousGetHandle()}/{Path.GetFileName(_path)}";

    private static bool PhysicalSyntax(string path) => Path.IsPathFullyQualified(path) && Path.GetFullPath(path) == path;

    private static SafeFileHandle OpenDirectory(string path)
    {
        const int flags = 0x200000 | 0x10000 | 0x20000 | 0x80000; // O_PATH | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC
        SafeFileHandle current = OpenAt(-100, "/", flags);
        try
        {
            foreach (string component in path.Split('/', StringSplitOptions.RemoveEmptyEntries))
            {
                var next = OpenAt(current.DangerousGetHandle().ToInt32(), component, flags);
                current.Dispose();
                current = next;
                if (current.IsInvalid) throw Denied();
            }
            return current;
        }
        catch { current.Dispose(); throw; }
    }

    private static void RequireMarker(string path, byte[] marker, SafeFileHandle owned)
    {
        using var file = OpenAt(-100, path, 0x800 | 0x20000 | 0x80000); // O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC
        Status status = Inspect(file);
        // S_IFREG with 0600 or 0400 only.
        if (!status.Equals(Inspect(owned)) || status.Mode is not (0x8180 or 0x8100) || status.Links != 1 || status.Owner != EffectiveUser()
            || status.Size is 0 or > 32768 || status.Size != (ulong)marker.Length)
            throw Denied();
        Span<byte> bytes = stackalloc byte[marker.Length + 1];
        if (RandomAccess.Read(file, bytes, 0) != marker.Length || !bytes[..^1].SequenceEqual(marker)
            || !status.Equals(Inspect(file)))
            throw Denied();
    }

    private static Status Inspect(SafeFileHandle file)
    {
        if (file.IsInvalid || Statx(file, "", 0x1000, 0x7ff, out Status status) != 0) throw Denied();
        return status;
    }

    public void Dispose()
    {
        _active = null;
        if (_directory.IsClosed) return;
        try
        {
            if (_owned is not null)
            {
                // Keep the published inode pinned so deletion and inode reuse cannot hide a replacement.
                string path = Target();
                using var held = OpenAt(-100, path, 0x200000 | 0x20000 | 0x80000);
                if (!held.IsInvalid)
                {
                    if (!Inspect(held).Equals(Inspect(_owned))) throw Denied();
                    File.Delete(path);
                }
                else if (Marshal.GetLastPInvokeError() != 2) throw Denied();
                if (Inspect(_owned).Links != 0) throw Denied();
            }
        }
        catch (Exception) { throw new InvalidOperationException(CleanupFailure); }
        finally
        {
            _logins.Clear();
            _marker = null;
            _owned?.Dispose();
            _directory.Dispose();
        }
    }

    [StructLayout(LayoutKind.Explicit, Size = 256)]
    private struct Status
    {
        [FieldOffset(16)] internal uint Links;
        [FieldOffset(20)] internal uint Owner;
        [FieldOffset(28)] internal ushort Mode;
        [FieldOffset(32)] internal ulong Inode;
        [FieldOffset(40)] internal ulong Size;
        [FieldOffset(96)] internal long Changed;
        [FieldOffset(104)] internal uint ChangedNanos;
        [FieldOffset(136)] internal ulong Device;
    }

    [DllImport("libc", EntryPoint = "openat", SetLastError = true)]
    private static extern SafeFileHandle OpenAt(int parent, [MarshalAs(UnmanagedType.LPUTF8Str)] string name, int flags);
    [DllImport("libc", EntryPoint = "statx")]
    private static extern int Statx(SafeFileHandle file, [MarshalAs(UnmanagedType.LPUTF8Str)] string name, int flags, uint mask, out Status status);
    [DllImport("libc", EntryPoint = "geteuid")]
    private static extern uint EffectiveUser();
}
