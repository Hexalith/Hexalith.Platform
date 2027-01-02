namespace Hexalith.Platform.Composition;

using System.Diagnostics;
using System.Globalization;
using System.Text;
using Hexalith.Builds.Tooling.Runtime;

/// <summary>Enumerates a bounded immutable owner tree without accepting truncated Git output or following working-tree links.</summary>
internal static class PlatformCurrentOwnerSourceInventory
{
    private const int _maxTreeListingCharacters = 65_536;
    private const int _maxRawTreeBytes = 262_144;
    private static readonly UTF8Encoding _strictUtf8 = new(encoderShouldEmitUTF8Identifier: false, throwOnInvalidBytes: true);

    /// <summary>Reads all tracked owner blobs outside references from one exact revision, preserving literal names.</summary>
    /// <param name="root">The already verified active owner root.</param>
    /// <param name="revision">The exact SHA-1 source revision being measured.</param>
    /// <param name="startupDeadlineUtc">The existing run's optional startup deadline, never extended by enumeration.</param>
    internal static IReadOnlyList<string> Read(string root, string revision, DateTimeOffset? startupDeadlineUtc)
    {
        if (!Path.IsPathFullyQualified(root) || !ObjectId(revision)) throw Refusal("input");
        if (startupDeadlineUtc is { } deadline && deadline <= DateTimeOffset.UtcNow) throw Refusal("budget");
        HashSet<string> verifiedDirectories = new(StringComparer.Ordinal);
        RequireDirectory(root, verifiedDirectories);
        Stopwatch elapsed = Stopwatch.StartNew();
        Stack<(string ObjectId, string Prefix, int Depth, bool Root)> pending = new();
        pending.Push((revision, "", 0, true));
        HashSet<string> files = new(StringComparer.Ordinal);
        int calls = 0;
        int entries = 0;

        ProcessStartInfo start = CompositionProcess.CreateStartInfo("git", ["cat-file", "--batch"], root, null);
        using Process process = new() { StartInfo = start };
        bool started = false;
        try
        {
            try { started = process.Start(); }
            catch (System.ComponentModel.Win32Exception) { throw Refusal("ls-tree start"); }
            if (!started) throw Refusal("ls-tree start");

            Stream input = process.StandardInput.BaseStream;
            Stream output = process.StandardOutput.BaseStream;
            // Drain stderr asynchronously so a failed git process never deadlocks on a full pipe.
            Task stderrDrain = process.StandardError.ReadToEndAsync();

            while (pending.TryPop(out var tree))
            {
                TimeSpan remaining = Remaining();
                if (++calls > 4096) throw Refusal("call-limit");
                if (remaining <= TimeSpan.Zero) throw Refusal("budget");

                byte[] payload = ReadTreeObject(process, input, output, tree.Root ? tree.ObjectId + "^{tree}" : tree.ObjectId, remaining);
                int offset = 0;
                int listingChars = 0;
                while (offset < payload.Length)
                {
                    if (++entries > 32768) throw Refusal("entry-limit");
                    int space = Array.IndexOf(payload, (byte)' ', offset);
                    if (space <= offset) throw Refusal("record");
                    string rawMode = Encoding.ASCII.GetString(payload, offset, space - offset);
                    string mode = rawMode == "40000" ? "040000" : rawMode;
                    string type = mode switch
                    {
                        "040000" => "tree",
                        "100644" or "100755" or "120000" => "blob",
                        "160000" => "commit",
                        _ => throw Refusal("mode"),
                    };

                    int nul = Array.IndexOf(payload, (byte)0, space + 1);
                    if (nul <= space + 1 || nul + 21 > payload.Length) throw Refusal("record");
                    string name;
                    try { name = _strictUtf8.GetString(payload, space + 1, nul - space - 1); }
                    catch (DecoderFallbackException) { throw Refusal("ls-tree encoding"); }

                    // Mirror ls-tree -z character length bound (65,536 chars per tree) before adding entries.
                    listingChars += (type == "commit" ? 55 : 53) + name.Length;
                    if (listingChars > _maxTreeListingCharacters) throw Refusal("ls-tree truncation");

                    if (name.Length == 0 || name is "." or ".."
                        || Path.IsPathRooted(name) || name.IndexOfAny([Path.DirectorySeparatorChar, Path.AltDirectorySeparatorChar]) >= 0)
                        throw Refusal("name");

                    string childOid = Convert.ToHexStringLower(payload, nul + 1, 20);
                    offset = nul + 21;

                    string relative = tree.Prefix + name;
                    if (relative.Length > 4096) throw Refusal("path-limit");
                    // This is the existing foreign-source exclusion, not a dependency traversal.
                    if (relative == "references" || relative.StartsWith("references/", StringComparison.Ordinal)) continue;
                    if (mode == "040000")
                    {
                        if (tree.Depth >= 64) throw Refusal("depth-limit");
                        RequireDirectory(Path.Combine(root, relative), verifiedDirectories);
                        pending.Push((childOid, relative + "/", tree.Depth + 1, false));
                    }
                    else if (type == "blob")
                    {
                        if (!files.Add(relative)) throw Refusal("duplicate");
                    }
                }
            }

            if (Remaining() <= TimeSpan.Zero) throw Refusal("budget");
            input.Close();
            TimeSpan exitWait = Remaining();
            if (exitWait <= TimeSpan.Zero) throw Refusal("budget");
            if (!process.WaitForExit((int)Math.Ceiling(Math.Min(exitWait.TotalMilliseconds, 10_000))))
                throw Refusal("ls-tree timeout");
            stderrDrain.GetAwaiter().GetResult();
            if (process.ExitCode != 0)
                throw Refusal("ls-tree exit " + process.ExitCode.ToString(CultureInfo.InvariantCulture));
            return files.Order(StringComparer.Ordinal).ToArray();
        }
        finally
        {
            if (started)
            {
                try
                {
                    if (!process.HasExited)
                    {
                        process.Kill(entireProcessTree: true);
                        process.WaitForExit(5_000);
                    }
                }
                catch (Exception)
                {
                    // Best-effort cleanup of the helper process.
                }
            }
        }

        TimeSpan Remaining()
        {
            TimeSpan cap = TimeSpan.FromSeconds(60) - elapsed.Elapsed;
            TimeSpan startup = startupDeadlineUtc is { } d ? d - DateTimeOffset.UtcNow : cap;
            return cap < startup ? cap : startup;
        }
    }

    private static byte[] ReadTreeObject(Process process, Stream input, Stream output, string spec, TimeSpan remaining)
    {
        TimeSpan stepBudget = remaining < TimeSpan.FromSeconds(10) ? remaining : TimeSpan.FromSeconds(10);
        using CancellationTokenSource cts = new(stepBudget);
        using CancellationTokenRegistration killOnTimeout = cts.Token.Register(() =>
        {
            try { if (!process.HasExited) process.Kill(entireProcessTree: true); }
            catch (Exception) { }
        });

        try
        {
            byte[] query = Encoding.ASCII.GetBytes(spec + "\n");
            input.Write(query, 0, query.Length);
            input.Flush();

            string header = ReadLineAscii(output, 256);
            if (header.EndsWith(" missing", StringComparison.Ordinal) || header.EndsWith(" ambiguous", StringComparison.Ordinal))
                throw Refusal("ls-tree exit 128");
            string[] parts = header.Split(' ');
            if (parts.Length != 3 || !ObjectId(parts[0]) || parts[1] != "tree"
                || !int.TryParse(parts[2], NumberStyles.None, CultureInfo.InvariantCulture, out int size) || size < 0)
                throw Refusal("ls-tree exit 128");
            if (size > _maxRawTreeBytes)
                throw Refusal("ls-tree truncation");

            byte[] payload = new byte[size];
            ReadExact(output, payload, 0, size);
            int trailing = output.ReadByte();
            if (trailing != '\n') throw Refusal("record");
            return payload;
        }
        catch (InvalidDataException)
        {
            throw;
        }
        catch (Exception) when (cts.IsCancellationRequested)
        {
            throw Refusal("ls-tree timeout");
        }
        catch (IOException)
        {
            throw Refusal("ls-tree exit 128");
        }
    }

    private static string ReadLineAscii(Stream stream, int maxBytes)
    {
        byte[] buffer = new byte[maxBytes];
        int count = 0;
        while (true)
        {
            int next = stream.ReadByte();
            if (next < 0) throw Refusal("ls-tree exit 128");
            if (next == '\n') return Encoding.ASCII.GetString(buffer, 0, count);
            if (count >= maxBytes) throw Refusal("record");
            buffer[count++] = (byte)next;
        }
    }

    private static void ReadExact(Stream stream, byte[] buffer, int offset, int count)
    {
        while (count > 0)
        {
            int read = stream.Read(buffer, offset, count);
            if (read <= 0) throw Refusal("ls-tree exit 128");
            offset += read;
            count -= read;
        }
    }

    private static bool ObjectId(string value) => value.Length == 40 && value.All(character => character is >= '0' and <= '9' or >= 'a' and <= 'f');

    private static void RequireDirectory(string path, HashSet<string> verifiedDirectories)
    {
        if (verifiedDirectories.Contains(path)) return;
        DirectoryInfo directory = new(path);
        if (!directory.Exists) throw Refusal("missing-directory");
        for (DirectoryInfo? current = directory; current is not null; current = current.Parent)
        {
            if (verifiedDirectories.Contains(current.FullName)) break;
            if (current.LinkTarget is not null) throw Refusal("directory-link");
            verifiedDirectories.Add(current.FullName);
        }
    }

    private static InvalidDataException Refusal(string reason) => new("The complete bounded current-owner source inventory is unavailable (" + reason + ").");
}
