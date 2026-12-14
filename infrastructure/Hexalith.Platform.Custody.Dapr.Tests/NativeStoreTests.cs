using System.Reflection;
using System.Text;
using System.Text.Json;
using Hexalith.Platform.Secrets.Runtime;
using Amazon.DynamoDBv2;
using Amazon.DynamoDBv2.Model;
using Amazon.S3;
using Amazon.S3.Model;
using Hexalith.Platform.Custody.Dapr;

// Native API doubles exercise the real store implementation; they establish no provider guarantee.
internal static class NativeStoreTests
{
    internal static async Task Run()
    {
        using var fixture = new Fixture(); byte[] enrollment = "{}"u8.ToArray();
        var profile = fixture.Profile with {
            Checkpoints = fixture.Profile.Checkpoints with { EnrollmentSha256 = CustodyJson.Hash(enrollment) },
            Originals = fixture.Profile.Originals with { EnrollmentSha256 = CustodyJson.Hash(enrollment) },
        };
        var objects = new Dictionary<string, byte[]> { ["enrollment"] = enrollment };
        _ = await fixture.Call(fixture.Wrap("native-store")).ConfigureAwait(false);
        objects["checkpoint/current"] = await CheckpointArchive.EncodeAsync(fixture.Store.State.Checkpoint, Seed, default).ConfigureAwait(false);
        var checkpoint = new ObjectVersion("checkpoint/current", "v1", CustodyJson.Hash(objects["checkpoint/current"]), objects["checkpoint/current"].Length, profile.RetainUntil);
        string head = JsonSerializer.Serialize(new AuthorityHead(fixture.Store.State.Head.Revision, checkpoint.Sha256, checkpoint, profile.EnrollmentDigest), new JsonSerializerOptions(CustodyBindingContract.Json) { WriteIndented = true }) + " \n";
        bool clone = false, missing = false, loseAck = false; int updates = 0, puts = 0;
        using var dynamo = ApiDouble.Create<IAmazonDynamoDB>((method, args) => method switch {
            "DescribeTableAsync" => Task.FromResult(new DescribeTableResponse { Table = new() { TableArn = profile.TableArn, TableId = clone ? "restored-id" : profile.TableId, TableStatus = TableStatus.ACTIVE } }),
            "GetItemAsync" => Get((GetItemRequest)args[0]!),
            "UpdateItemAsync" => Update((UpdateItemRequest)args[0]!),
            _ => throw new Exception("Unexpected native method " + method),
        });
        using var s3 = ApiDouble.Create<IAmazonS3>((method, args) => method switch {
            "GetBucketVersioningAsync" => Task.FromResult(new GetBucketVersioningResponse { VersioningConfig = new() { Status = VersionStatus.Enabled } }),
            "GetObjectAsync" => Read((GetObjectRequest)args[0]!),
            "PutObjectAsync" => Put((PutObjectRequest)args[0]!),
            _ => throw new Exception("Unexpected native method " + method),
        });
        var store = new AwsAuthorityStore(profile, dynamo, s3, TimeProvider.System);
        var current = await store.ReadAsync("tenant", default).ConfigureAwait(false);
        _ = await store.ReadImmutableAsync(checkpoint with { RetainUntil = DateTimeOffset.UtcNow.AddDays(-1) }, default).ConfigureAwait(false);
        // Native lock is still beyond the original floor: extending retention cannot strand an exact original.
        clone = true; await Refused(() => store.ReadAsync("tenant", default)).ConfigureAwait(false); clone = false;
        missing = true; await Refused(() => store.ReadAsync("tenant", default)).ConfigureAwait(false); missing = false;
        var exhausted = SemanticProvider.Clone(current);
        for (int i = 0; i < 10001; i++) exhausted.Originals["capacity-" + i] = new(Fixture.Digest, "lookup-original", null, null);
        await Refused(() => store.CommitAsync(current, exhausted, default)).ConfigureAwait(false);
        if (puts != 0 || updates != 0) throw new Exception("Exhausted counts performed a native write.");
        var oversized = SemanticProvider.Clone(current);
        for (int i = 0; i < 9000; i++) { string hold = i.ToString("D5") + new string('h', 2040); oversized.Pins[hold] = new(hold, Fixture.Digest, 1, "guard"); }
        await Refused(() => store.CommitAsync(current, oversized, default)).ConfigureAwait(false);
        if (puts != 0 || updates != 0) throw new Exception("Exhausted index capacity performed a native write.");
        loseAck = true; await Refused(() => store.CommitAsync(current, SemanticProvider.Clone(current), default)).ConfigureAwait(false);
        var advanced = await store.ReadAsync("tenant", default).ConfigureAwait(false);
        if (advanced.Head.Revision != current.Head.Revision + 1 || updates != 1 || puts != 1) throw new Exception("Lost acknowledgement retried, rewrote an unchanged payload, or failed to select durable head.");
        await Refused(() => store.CommitAsync(current, SemanticProvider.Clone(current), default)).ConfigureAwait(false);
        if (updates != 2) throw new Exception("Stale head comparison did not execute exactly one CAS.");
        return;

        Task<ObjectVersion> Seed(ReadOnlyMemory<byte> bytes, string category, CancellationToken token) {
            string key = category + "/" + Guid.NewGuid().ToString("N"); objects.Add(key, bytes.ToArray());
            return Task.FromResult(new ObjectVersion(key, "v1", CustodyJson.Hash(bytes.Span), bytes.Length, profile.RetainUntil));
        }
        Task<GetItemResponse> Get(GetItemRequest request) {
            if (request.ConsistentRead != true || request.TableName != profile.TableArn) throw new Exception("Current read lost identity/strong consistency.");
            return Task.FromResult(new GetItemResponse { Item = missing ? [] : new() { ["head"] = new() { S = head } } });
        }
        Task<UpdateItemResponse> Update(UpdateItemRequest request) {
            updates++;
            if (request.ConditionExpression != "#head = :previous" || request.ExpressionAttributeValues[":previous"].S != head)
                throw new ConditionalCheckFailedException("Synthetic exact CAS conflict.");
            head = request.ExpressionAttributeValues[":next"].S;
            if (loseAck) { loseAck = false; throw new HttpRequestException("Synthetic lost CAS acknowledgement."); }
            return Task.FromResult(new UpdateItemResponse());
        }
        Task<GetObjectResponse> Read(GetObjectRequest request) {
            if (request.ExpectedBucketOwner != "000000000000") throw new Exception("Bucket owner unpinned.");
            byte[] bytes = objects[request.Key];
            return Task.FromResult(new GetObjectResponse { VersionId = "v1", ContentLength = bytes.Length, ResponseStream = new MemoryStream(bytes),
                ObjectLockMode = ObjectLockMode.Compliance, ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime });
        }
        async Task<PutObjectResponse> Put(PutObjectRequest request) {
            puts++;
            if (request.IfNoneMatch != "*" || request.ObjectLockMode != ObjectLockMode.Compliance) throw new Exception("Immutable write lost no-replace/retention constraint.");
            using var bytes = new MemoryStream(); await request.InputStream.CopyToAsync(bytes).ConfigureAwait(false); objects.Add(request.Key, bytes.ToArray());
            return new PutObjectResponse { VersionId = "v1" };
        }
    }
    internal static async Task BoundedIntentResultStream()
    {
        using var fixture = new Fixture();
        var profile = fixture.Profile;
        int getCalls = 0;
        Func<GetObjectRequest, Task<GetObjectResponse>> getHandler = _ => throw new Exception("No S3 GetObject handler configured.");
        using var dynamo = ApiDouble.Create<IAmazonDynamoDB>((method, _) => throw new Exception("Unexpected DynamoDB call " + method));
        using var s3 = ApiDouble.Create<IAmazonS3>((method, args) => method switch {
            "GetObjectAsync" => HandleGet((GetObjectRequest)args[0]!),
            _ => throw new Exception("Unexpected S3 method " + method),
        });
        var store = new AwsAuthorityStore(profile, dynamo, s3, TimeProvider.System);

        // 1. Valid exact-length intent result succeeds and verifies via ReadObjectAsync.
        byte[] validPayload = Encoding.UTF8.GetBytes("{\"status\":\"ok\"}");
        getCalls = 0;
        getHandler = _ => Task.FromResult(new GetObjectResponse {
            VersionId = "v1",
            ContentLength = validPayload.Length,
            ResponseStream = new MemoryStream(validPayload),
            ObjectLockMode = ObjectLockMode.Compliance,
            ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime,
        });
        var found = await store.FindIntentResultAsync("journal/native-result/valid", default).ConfigureAwait(false);
        if (found is null || found.Bytes != validPayload.Length || found.VersionId != "v1"
            || found.Sha256 != CustodyJson.Hash(validPayload) || getCalls != 2)
            throw new Exception("Valid FindIntentResultAsync did not return the expected verified ObjectVersion.");

        // 2. Oversized 1 GiB stream exceeding small ContentLength aborts immediately without buffering excess.
        using var hugeOverrun = new CountingRepeatingStream(1024L * 1024 * 1024);
        getCalls = 0;
        getHandler = _ => Task.FromResult(new GetObjectResponse {
            VersionId = "v1",
            ContentLength = 64,
            ResponseStream = hugeOverrun,
            ObjectLockMode = ObjectLockMode.Compliance,
            ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime,
        });
        await RefusedUnavailable(() => store.FindIntentResultAsync("journal/native-result/huge-overrun", default)).ConfigureAwait(false);
        if (hugeOverrun.BytesRead > 65 || getCalls != 1)
            throw new Exception($"FindIntentResultAsync did not abort oversized stream promptly (bytesRead={hugeOverrun.BytesRead}, getCalls={getCalls}).");

        // 3. Single-byte overrun (65 bytes for ContentLength=64) fails closed before ReadObjectAsync.
        using var oneByteOverrun = new CountingRepeatingStream(65);
        getCalls = 0;
        getHandler = _ => Task.FromResult(new GetObjectResponse {
            VersionId = "v1",
            ContentLength = 64,
            ResponseStream = oneByteOverrun,
            ObjectLockMode = ObjectLockMode.Compliance,
            ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime,
        });
        await RefusedUnavailable(() => store.FindIntentResultAsync("journal/native-result/one-byte-overrun", default)).ConfigureAwait(false);
        if (oneByteOverrun.BytesRead > 65 || getCalls != 1)
            throw new Exception($"FindIntentResultAsync failed on 1-byte overrun (bytesRead={oneByteOverrun.BytesRead}, getCalls={getCalls}).");

        // 4. Stream exceeding MaximumOriginalBytes when ContentLength == MaximumOriginalBytes aborts at limit + 1.
        long maxOriginal = CustodyBindingContract.MaximumOriginalBytes;
        using var overMaxOriginal = new CountingRepeatingStream(maxOriginal + 1024L * 1024);
        getCalls = 0;
        getHandler = _ => Task.FromResult(new GetObjectResponse {
            VersionId = "v1",
            ContentLength = maxOriginal,
            ResponseStream = overMaxOriginal,
            ObjectLockMode = ObjectLockMode.Compliance,
            ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime,
        });
        await RefusedUnavailable(() => store.FindIntentResultAsync("journal/native-result/over-max-original", default)).ConfigureAwait(false);
        if (overMaxOriginal.BytesRead > maxOriginal + 1 || getCalls != 1)
            throw new Exception($"FindIntentResultAsync did not abort stream exceeding MaximumOriginalBytes (bytesRead={overMaxOriginal.BytesRead}, getCalls={getCalls}).");

        // 5. Truncated stream (shorter than ContentLength) fails closed.
        using var truncated = new CountingRepeatingStream(32);
        getCalls = 0;
        getHandler = _ => Task.FromResult(new GetObjectResponse {
            VersionId = "v1",
            ContentLength = 64,
            ResponseStream = truncated,
            ObjectLockMode = ObjectLockMode.Compliance,
            ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime,
        });
        await RefusedUnavailable(() => store.FindIntentResultAsync("journal/native-result/truncated", default)).ConfigureAwait(false);
        if (getCalls != 1)
            throw new Exception("Truncated native result should fail before ReadObjectAsync.");

        // 6. Invalid ContentLength (0 and MaximumOriginalBytes + 1) and null ResponseStream fail closed without reading.
        foreach (long invalidLength in new[] { 0L, maxOriginal + 1 })
        {
            using var untouched = new CountingRepeatingStream(128);
            getCalls = 0;
            getHandler = _ => Task.FromResult(new GetObjectResponse {
                VersionId = "v1",
                ContentLength = invalidLength,
                ResponseStream = untouched,
                ObjectLockMode = ObjectLockMode.Compliance,
                ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime,
            });
            await RefusedUnavailable(() => store.FindIntentResultAsync("journal/native-result/invalid-length", default)).ConfigureAwait(false);
            if (untouched.BytesRead != 0 || getCalls != 1)
                throw new Exception($"Invalid ContentLength={invalidLength} read {untouched.BytesRead} bytes.");
        }

        getCalls = 0;
        getHandler = _ => Task.FromResult(new GetObjectResponse {
            VersionId = "v1",
            ContentLength = 16,
            ResponseStream = null,
            ObjectLockMode = ObjectLockMode.Compliance,
            ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime,
        });
        await RefusedUnavailable(() => store.FindIntentResultAsync("journal/native-result/null-stream", default)).ConfigureAwait(false);

        // 7. S3 404 NotFound still returns null.
        getCalls = 0;
        getHandler = _ => Task.FromException<GetObjectResponse>(new AmazonS3Exception("missing") { StatusCode = System.Net.HttpStatusCode.NotFound });
        if (await store.FindIntentResultAsync("journal/native-result/missing", default).ConfigureAwait(false) is not null)
            throw new Exception("NotFound native result should return null.");

        // 8. ReadImmutableAsync (ReadObjectAsync) also enforces the shared bounded reader on ContentLength overrun.
        using var archiveOverrun = new CountingRepeatingStream(1024L * 1024 * 1024);
        getCalls = 0;
        getHandler = _ => Task.FromResult(new GetObjectResponse {
            VersionId = "v1",
            ContentLength = 64,
            ResponseStream = archiveOverrun,
            ObjectLockMode = ObjectLockMode.Compliance,
            ObjectLockRetainUntilDate = profile.RetainUntil.UtcDateTime,
        });
        var archivedVersion = new ObjectVersion("original/oversized-stream", "v1", Fixture.Digest, 64, profile.RetainUntil);
        await RefusedUnavailable(() => store.ReadImmutableAsync(archivedVersion, default)).ConfigureAwait(false);
        if (archiveOverrun.BytesRead > 65 || getCalls != 1)
            throw new Exception($"ReadImmutableAsync did not abort oversized stream promptly (bytesRead={archiveOverrun.BytesRead}, getCalls={getCalls}).");

        return;

        Task<GetObjectResponse> HandleGet(GetObjectRequest request)
        {
            getCalls++;
            if (request.ExpectedBucketOwner != "000000000000") throw new Exception("Bucket owner unpinned.");
            return getHandler(request);
        }
    }
    private static async Task Refused(Func<Task> action)
    {
        try { await action().ConfigureAwait(false); }
        catch (Exception e) when (e is AuthorityUnavailableException or AuthorityConflictException or HttpRequestException) { return; }
        throw new Exception("Native store did not fail closed.");
    }
    private static async Task RefusedUnavailable(Func<Task> action)
    {
        try { await action().ConfigureAwait(false); }
        catch (AuthorityUnavailableException) { return; }
        throw new Exception("Native store did not fail closed with AuthorityUnavailableException.");
    }
    private sealed class CountingRepeatingStream(long totalBytes, byte fillByte = (byte)'x') : Stream
    {
        private long position;
        internal long BytesRead => position;
        public override bool CanRead => true;
        public override bool CanSeek => false;
        public override bool CanWrite => false;
        public override long Length => throw new NotSupportedException();
        public override long Position
        {
            get => throw new NotSupportedException();
            set => throw new NotSupportedException();
        }
        public override void Flush() { }
        public override int Read(byte[] buffer, int offset, int count) => Read(buffer.AsSpan(offset, count));
        public override int Read(Span<byte> buffer)
        {
            long remaining = totalBytes - position;
            if (remaining <= 0) return 0;
            int toCopy = (int)Math.Min(buffer.Length, remaining);
            buffer[..toCopy].Fill(fillByte);
            position += toCopy;
            return toCopy;
        }
        public override ValueTask<int> ReadAsync(Memory<byte> buffer, CancellationToken cancellationToken = default)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return ValueTask.FromResult(Read(buffer.Span));
        }
        public override Task<int> ReadAsync(byte[] buffer, int offset, int count, CancellationToken cancellationToken)
        {
            cancellationToken.ThrowIfCancellationRequested();
            return Task.FromResult(Read(buffer, offset, count));
        }
        public override long Seek(long offset, SeekOrigin origin) => throw new NotSupportedException();
        public override void SetLength(long value) => throw new NotSupportedException();
        public override void Write(byte[] buffer, int offset, int count) => throw new NotSupportedException();
    }
}
public class ApiDouble : DispatchProxy
{
    internal Func<string, object?[], object?> Handler = null!;
    internal static T Create<T>(Func<string, object?[], object?> handler) where T : class
    { var result = Create<T, ApiDouble>(); ((ApiDouble)(object)result).Handler = handler; return result; }
    protected override object? Invoke(MethodInfo? targetMethod, object?[]? args) => targetMethod?.Name == "Dispose" ? null : Handler(targetMethod!.Name, args ?? []);
}
