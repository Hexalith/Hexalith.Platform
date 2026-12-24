namespace Hexalith.Platform.Identity;

using System.Runtime.InteropServices;
using System.Security.Cryptography;
using Microsoft.Win32.SafeHandles;

/// <summary>Single-writer Linux handoff. Only a pinned inode published by this instance can be consumed.</summary>
internal sealed class WorksRegistryCredentialFile : IDisposable
{
    internal const string CleanupFailure = "Registry access cleanup could not be verified.";
    private readonly string _path;
    private readonly SafeFileHandle _directory;
    private byte[]? _digest;
    private SafeFileHandle? _owned;

    internal bool CleanupFailed { get; private set; }

    internal WorksRegistryCredentialFile(string path, IReadOnlyCollection<string> sources, string evidence)
    {
        try
        {
            if (!OperatingSystem.IsLinux() || !PhysicalSyntax(path) || Path.GetFileName(path).Length == 0)
                throw Denied();
            if (sources.Count == 0) throw Denied();
            foreach (string excluded in sources.Append(evidence))
            {
                if (!PhysicalSyntax(excluded) || path == excluded || path.StartsWith(excluded.TrimEnd('/') + "/", StringComparison.Ordinal))
                    throw Denied();
                using var root = OpenDirectory(excluded);
            }
            _path = path;
            _directory = OpenDirectory(Path.GetDirectoryName(path)!);
        }
        catch (Exception) { throw Denied(); }
    }

    internal async Task PublishAsync(byte[] replacement, Func<CancellationToken, Task> revalidate,
        CancellationToken token, Action? beforeReplace = null,
        Func<string, string, CancellationToken, Task>? track = null)
    {
        if (replacement.Length is 0 or > 32768 || track is not null && Path.GetFileName(_path) != "access")
            throw Denied();
        byte[] digest = SHA256.HashData(replacement);
        string target = Target();
        if (_digest is not null) Verify(target, _digest, _owned!);
        Guid nonce = Guid.NewGuid();
        string staging = target + "." + nonce.ToString("N");
        Task RegisterAsync(string phase, SafeFileHandle handle)
        {
            if (track is null) return Task.CompletedTask;
            Status id = Inspect(handle);
            return track(phase, FormattableString.Invariant($"{nonce:D}:{id.Device}:{id.Inode}"), token);
        }
        if (!OperatingSystem.IsLinux()) throw Denied();
        bool staged = false;
        SafeFileHandle? stagedFile = null;
        try
        {
            await RegisterAsync("stage", _directory).ConfigureAwait(false);
            token.ThrowIfCancellationRequested();
            // Until the independent observer pins this inode, a crash must
            // leave no name to adopt or unlink. Require Linux O_TMPFILE.
            int directory = _directory.DangerousGetHandle().ToInt32();
            stagedFile = OpenTemporaryAt(directory, ".", 0x410000 | 0x80000 | 2, 0x180); // O_TMPFILE | O_CLOEXEC | O_RDWR, 0600
            Status created = Inspect(stagedFile);
            if (created.Mode != 0x8180 || created.Links != 0 || created.Owner != EffectiveUser()
                || created.Device != Inspect(_directory).Device || created.Size != 0) throw Denied();
            await RegisterAsync("created", stagedFile).ConfigureAwait(false);
            token.ThrowIfCancellationRequested();
            if (Target() != target || !created.Equals(Inspect(stagedFile))) throw Denied();
            if (LinkAt(-100, $"/proc/self/fd/{stagedFile.DangerousGetHandle()}", directory,
                Path.GetFileName(staging), 0x400) != 0) throw Denied(); // AT_SYMLINK_FOLLOW, exclusive link
            staged = true;
            if (Inspect(stagedFile).Links != 1) throw Denied();
            RandomAccess.Write(stagedFile, replacement, 0);
            beforeReplace?.Invoke();
            await revalidate(token).ConfigureAwait(false);
            Verify(staging, digest, stagedFile);
            if (_digest is not null) Verify(target, _digest, _owned!);
            token.ThrowIfCancellationRequested();
            File.Move(staging, Target(), overwrite: _digest is not null);
            staged = false;
            _digest = digest;
            using SafeFileHandle? previous = _owned;
            _owned = stagedFile;
            stagedFile = null;
            if (previous is not null)
            {
                // A concurrent link after the final check must not silently survive rotation.
                CleanupFailed = true;
                if (Inspect(previous).Links != 0) throw new InvalidOperationException(CleanupFailure);
                CleanupFailed = false;
            }
            Verify(target, digest, _owned);
            await RegisterAsync("publish", _owned).ConfigureAwait(false);
            Verify(Target(), digest, _owned);
        }
        finally
        {
            try
            {
                if (staged) RemoveOwned(staging, stagedFile!);
            }
            catch (Exception)
            {
                CleanupFailed = true;
                throw new InvalidOperationException(CleanupFailure);
            }
            finally { stagedFile?.Dispose(); }
        }
    }

    internal void Verify() => Verify(Target(), _digest ?? throw Denied(), _owned!);

    internal void VerifyHandoff()
    {
        if (_owned is not null) Verify();
        else
        {
            // Before login even a dangling link is foreign. Only ENOENT on
            // the held, revalidated parent proves that the path is unused.
            using var held = OpenAt(-100, Target(), 0x200000 | 0x20000 | 0x80000);
            if (!held.IsInvalid || Marshal.GetLastPInvokeError() != 2) throw Denied();
        }
    }

    internal string ReadAccess()
    {
        byte[] bytes = Read(Target(), _digest ?? throw Denied(), _owned!);
        try { return System.Text.Encoding.ASCII.GetString(bytes); }
        finally { CryptographicOperations.ZeroMemory(bytes); }
    }

    private static void Verify(string path, byte[] digest, SafeFileHandle owned) =>
        CryptographicOperations.ZeroMemory(Read(path, digest, owned));

    private static InvalidOperationException Denied() => new("Registry access unavailable.");

    // All operations stay relative to a held no-follow parent. Recheck that the absolute
    // path still names that directory on each use, including publication after renewal.
    private string Target()
    {
        if (_directory.IsClosed || CleanupFailed) throw Denied();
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

    private static byte[] Read(string path, byte[] digest, SafeFileHandle owned)
    {
        using var file = OpenAt(-100, path, 0x800 | 0x20000 | 0x80000); // O_NONBLOCK | O_NOFOLLOW | O_CLOEXEC
        Status status = Inspect(file);
        // S_IFREG with 0600 or 0400 only.
        if (!status.Equals(Inspect(owned)) || status.Mode is not (0x8180 or 0x8100) || status.Links != 1 || status.Owner != EffectiveUser()
            || status.Size is 0 or > 32768)
            throw Denied();
        byte[] bytes = new byte[status.Size];
        try
        {
            if (RandomAccess.Read(file, bytes, 0) != bytes.Length || !status.Equals(Inspect(file))
                || !CryptographicOperations.FixedTimeEquals(SHA256.HashData(bytes), digest))
                throw Denied();
            return bytes;
        }
        catch
        {
            CryptographicOperations.ZeroMemory(bytes);
            throw;
        }
    }

    private static Status Inspect(SafeFileHandle file)
    {
        if (file.IsInvalid || Statx(file, "", 0x1000, 0x7ff, out Status status) != 0) throw Denied();
        return status;
    }

    private static void RemoveOwned(string path, SafeFileHandle owned)
    {
        using var held = OpenAt(-100, path, 0x200000 | 0x20000 | 0x80000);
        if (!held.IsInvalid)
        {
            Status current = Inspect(held);
            // Unlink only our pinned name. Any surviving alias still fails the
            // zero-link check below and must be quarantined by recovery.
            if (!current.Equals(Inspect(owned))) throw Denied();
            File.Delete(path);
        }
        else if (Marshal.GetLastPInvokeError() != 2) throw Denied();
        if (Inspect(owned).Links != 0) throw Denied();
    }

    public void Dispose()
    {
        if (_directory.IsClosed) return;
        try
        {
            // Cleanup follows the held directory even when the absolute path no longer resolves.
            if (_owned is not null) RemoveOwned(HeldPath, _owned);
            if (CleanupFailed) throw Denied();
        }
        catch (Exception) { throw new InvalidOperationException(CleanupFailure); }
        finally
        {
            _digest = null;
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
    [DllImport("libc", EntryPoint = "openat", SetLastError = true)]
    private static extern SafeFileHandle OpenTemporaryAt(int parent, [MarshalAs(UnmanagedType.LPUTF8Str)] string name,
        int flags, uint mode);
    [DllImport("libc", EntryPoint = "linkat", SetLastError = true)]
    private static extern int LinkAt(int source, [MarshalAs(UnmanagedType.LPUTF8Str)] string from, int directory,
        [MarshalAs(UnmanagedType.LPUTF8Str)] string to, int flags);
    [DllImport("libc", EntryPoint = "statx")]
    private static extern int Statx(SafeFileHandle file, [MarshalAs(UnmanagedType.LPUTF8Str)] string name, int flags, uint mask, out Status status);
    [DllImport("libc", EntryPoint = "geteuid")]
    private static extern uint EffectiveUser();
}
