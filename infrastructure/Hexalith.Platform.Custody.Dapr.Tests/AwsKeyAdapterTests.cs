using System.Security.Cryptography;
using System.Text.Json;
using Amazon.KeyManagementService;
using Amazon.KeyManagementService.Model;
using Hexalith.Platform.Custody;
using Hexalith.Platform.Custody.Dapr;
using Hexalith.Platform.Secrets.Runtime;

internal static class AwsKeyAdapterTests
{
    internal static async Task Run()
    {
        using var fixture = new Fixture(); var baseline = fixture.Profile;
        var native = baseline.Epochs.Select(e => (Arn: e.KeyArn, Id: e.KeyId)).Concat(baseline.Keks.Select(k => (Arn: k.ProtectorArn, Id: k.ProtectorKeyId)))
            .ToDictionary(k => k.Arn, k => (k.Id, Key: RandomNumberGenerator.GetBytes(32)), StringComparer.Ordinal);
        var tenantKek = RandomNumberGenerator.GetBytes(32); var pending = new HashSet<string>(StringComparer.Ordinal);
        bool substitute = false; int encrypts = 0, decrypts = 0, copies = 0, schedules = 0;
        Func<string, string?>? decryptKeyIdOverride = null;
        Func<byte[], MemoryStream?>? decryptPlaintextOverride = null;
        Func<string, string?>? encryptKeyIdOverride = null;
        Func<string, string?>? reencryptSourceKeyIdOverride = null;
        Func<string, string?>? reencryptDestinationKeyIdOverride = null;
        byte[]? lastDecryptPlaintextBuffer = null;
        Dictionary<string,string> Outer(string tenant, string epoch) => new() { ["authority"] = baseline.Enrollment.AuthorityId,
            ["incarnation"] = baseline.Enrollment.AuthorityIncarnation, ["tenant"] = tenant, ["epoch"] = epoch, ["purpose"] = "custody-outer-key-v1" };
        Dictionary<string,string> Kek(string tenant, string version) => new() { ["authority"] = baseline.Enrollment.AuthorityId,
            ["tenant"] = tenant, ["kekVersion"] = version, ["purpose"] = "custody-tenant-kek-v1" };
        var profile = baseline with { Keks = baseline.Keks.Select(k => k with { EncryptedKey = Encrypt(k.ProtectorArn, tenantKek, Kek(k.TenantId,k.Version)) }).ToArray() };
        using var kms = ApiDouble.Create<IAmazonKeyManagementService>((method,args) => method switch {
            "DescribeKeyAsync" => Describe((DescribeKeyRequest)args[0]!),
            "EncryptAsync" => EncryptRequest((EncryptRequest)args[0]!),
            "DecryptAsync" => DecryptRequest((DecryptRequest)args[0]!),
            "ReEncryptAsync" => Copy((ReEncryptRequest)args[0]!),
            "ScheduleKeyDeletionAsync" => Schedule((ScheduleKeyDeletionRequest)args[0]!),
            _ => throw new Exception("Unexpected native key method " + method),
        });
        try
        {
            var epochs = new AwsEpochOperations(profile, kms); var keys = new AwsKeyAccess(profile, kms);
            var tenantKekConfig = profile.Keks.Single(k => k.TenantId == "tenant" && k.Version == "kek");
            var e1 = profile.Epochs.Single(e => e.OpaqueId == "e1");
            var e2 = profile.Epochs.Single(e => e.OpaqueId == "e2");
            const string foreignArn = "arn:aws:kms:eu-west-1:999999999999:key/substituted";

            byte[] kek = await keys.ReadTenantKekAsync("tenant", "kek", default).ConfigureAwait(false);
            AssertBufferZeroed(lastDecryptPlaintextBuffer, "Tenant KEK plaintext buffer was not zeroed after happy-path decrypt.");
            var input = fixture.Wrap("aws-root").WrapInput!;
            var registration = await KeyEnvelopeBuilder.WrapAsync(input, kek, "e1", epochs, default).ConfigureAwait(false);
            byte[] outer = await keys.ReadOuterKeyAsync(registration, default).ConfigureAwait(false);
            AssertBufferZeroed(lastDecryptPlaintextBuffer, "Outer key plaintext buffer was not zeroed after happy-path decrypt.");
            byte[] root = KeyEnvelopeBuilder.Unwrap(registration, outer, kek);
            if (!root.AsSpan().SequenceEqual(Fixture.Root)) throw new Exception("Real AWS adapter roundtrip changed root.");
            CryptographicOperations.ZeroMemory(root); CryptographicOperations.ZeroMemory(outer);
            var copied = registration with { Epoch = "e2", EncryptedOuterKey = await epochs.ReencryptOuterKeyAsync("e1", "e2", "tenant", registration.EncryptedOuterKey, default).ConfigureAwait(false) };
            outer = await keys.ReadOuterKeyAsync(copied, default).ConfigureAwait(false); root = KeyEnvelopeBuilder.Unwrap(copied, outer, kek);
            if (!root.AsSpan().SequenceEqual(Fixture.Root) || encrypts != 1 || decrypts != 3 || copies != 1) throw new Exception("Exact survivor context/copy changed root.");
            CryptographicOperations.ZeroMemory(root); CryptographicOperations.ZeroMemory(outer); CryptographicOperations.ZeroMemory(kek);

            // Exercise AwsKeyAccess.DecryptAsync response ARN validation directly while DescribeKeyAsync returns valid matching metadata.
            foreach (var badKeyId in new string?[] { e1.KeyArn, foreignArn, tenantKekConfig.ProtectorKeyId, tenantKekConfig.ProtectorArn.ToUpperInvariant(), "", null })
            {
                int beforeDecrypts = decrypts;
                decryptKeyIdOverride = _ => badKeyId;
                await Refused(() => keys.ReadTenantKekAsync("tenant", "kek", default)).ConfigureAwait(false);
                if (decrypts != beforeDecrypts + 1) throw new Exception("Mismatched DecryptResponse.KeyId test did not reach kms.DecryptAsync for tenant KEK.");
                AssertBufferZeroed(lastDecryptPlaintextBuffer, "Tenant KEK plaintext buffer was not zeroed after mismatched DecryptResponse.KeyId refusal.");
            }
            foreach (var badKeyId in new string?[] { e2.KeyArn, foreignArn, e1.KeyId, e1.KeyArn.ToUpperInvariant(), "", null })
            {
                int beforeDecrypts = decrypts;
                decryptKeyIdOverride = _ => badKeyId;
                await Refused(() => keys.ReadOuterKeyAsync(registration, default)).ConfigureAwait(false);
                if (decrypts != beforeDecrypts + 1) throw new Exception("Mismatched DecryptResponse.KeyId test did not reach kms.DecryptAsync for outer key.");
                AssertBufferZeroed(lastDecryptPlaintextBuffer, "Outer key plaintext buffer was not zeroed after mismatched DecryptResponse.KeyId refusal.");
            }
            decryptKeyIdOverride = null;

            // Exercise null and wrong-length DecryptResponse.Plaintext handling (must refuse cleanly with AuthorityUnavailableException, never NullReferenceException).
            int beforeNullPlaintext = decrypts;
            decryptPlaintextOverride = _ => null;
            await Refused(() => keys.ReadOuterKeyAsync(registration, default)).ConfigureAwait(false);
            if (decrypts != beforeNullPlaintext + 1) throw new Exception("Null DecryptResponse.Plaintext test did not reach kms.DecryptAsync.");
            decryptKeyIdOverride = _ => foreignArn;
            await Refused(() => keys.ReadOuterKeyAsync(registration, default)).ConfigureAwait(false);
            if (decrypts != beforeNullPlaintext + 2) throw new Exception("Null DecryptResponse.Plaintext + mismatched KeyId test did not reach kms.DecryptAsync.");
            decryptKeyIdOverride = null;
            decryptPlaintextOverride = _ => {
                byte[] shortPlain = RandomNumberGenerator.GetBytes(16);
                lastDecryptPlaintextBuffer = shortPlain;
                return new MemoryStream(shortPlain, 0, shortPlain.Length, writable: true, publiclyVisible: true);
            };
            await Refused(() => keys.ReadOuterKeyAsync(registration, default)).ConfigureAwait(false);
            if (decrypts != beforeNullPlaintext + 3) throw new Exception("Short DecryptResponse.Plaintext test did not reach kms.DecryptAsync.");
            AssertBufferZeroed(lastDecryptPlaintextBuffer, "Short plaintext buffer was not zeroed after refusal.");
            decryptPlaintextOverride = null;

            // Exercise AwsEpochOperations response ARN checks while DescribeKeyAsync returns valid matching metadata.
            int beforeEncrypts = encrypts;
            encryptKeyIdOverride = _ => foreignArn;
            await Refused(() => epochs.EncryptOuterKeyAsync("e2", "tenant", Fixture.Root, default)).ConfigureAwait(false);
            if (encrypts != beforeEncrypts + 1) throw new Exception("Mismatched EncryptResponse.KeyId test did not reach kms.EncryptAsync.");
            encryptKeyIdOverride = null;

            int beforeCopies = copies;
            reencryptSourceKeyIdOverride = _ => foreignArn;
            await Refused(() => epochs.ReencryptOuterKeyAsync("e1", "e2", "tenant", registration.EncryptedOuterKey, default)).ConfigureAwait(false);
            if (copies != beforeCopies + 1) throw new Exception("Mismatched ReEncryptResponse.SourceKeyId test did not reach kms.ReEncryptAsync.");
            reencryptSourceKeyIdOverride = null;

            reencryptDestinationKeyIdOverride = _ => foreignArn;
            await Refused(() => epochs.ReencryptOuterKeyAsync("e1", "e2", "tenant", registration.EncryptedOuterKey, default)).ConfigureAwait(false);
            if (copies != beforeCopies + 2) throw new Exception("Mismatched ReEncryptResponse.KeyId test did not reach kms.ReEncryptAsync.");
            reencryptDestinationKeyIdOverride = null;

            // Exercise the hosted provider conformance path wired with real AwsEpochOperations + AwsKeyAccess over ApiDouble.
            fixture.UseNative(profile, epochs, keys);
            var hostedWrapRequest = fixture.Wrap("hosted-aws-root");
            int wrapEncryptsBefore = encrypts, wrapDecryptsBefore = decrypts;
            var hostedWrapped = await fixture.Call(hostedWrapRequest).ConfigureAwait(false);
            var hostedRegistration = hostedWrapped.WrappedRegistration!;
            if (hostedRegistration is null || encrypts != wrapEncryptsBefore + 1 || decrypts != wrapDecryptsBefore + 1)
                throw new Exception("Hosted provider wrap did not execute real AWS key adapters.");
            var hostedUnwrapUse = new CustodyBindingKeyUseV1("lease-hosted-ok", "delivery-hosted-ok", "recipient", "transport", hostedRegistration.OpaqueWrappedKeyReference);
            int okUnwrapDecryptsBefore = decrypts;
            var hostedUnwrapped = await fixture.Call(fixture.Request("unwrap", hostedRegistration, keyUse: hostedUnwrapUse)).ConfigureAwait(false);
            if (hostedUnwrapped.KeyDelivery is null || !hostedUnwrapped.KeyDelivery.RootKey.AsSpan().SequenceEqual(Fixture.Root) || decrypts != okUnwrapDecryptsBefore + 2)
                throw new Exception("Hosted provider unwrap with real AwsKeyAccess failed happy path.");
            CryptographicOperations.ZeroMemory(hostedUnwrapped.KeyDelivery.RootKey);

            // Hosted provider unwrap must fail closed when KMS DecryptResponse.KeyId mismatches on outer key decrypt.
            var mismatchOuterUse = new CustodyBindingKeyUseV1("lease-hosted-mismatch-outer", "delivery-hosted-mismatch-outer", "recipient", "transport", hostedRegistration.OpaqueWrappedKeyReference);
            int mismatchOuterDecryptsBefore = decrypts;
            decryptKeyIdOverride = arn => arn == e1.KeyArn ? foreignArn : arn;
            await Refused(() => fixture.Call(fixture.Request("unwrap", hostedRegistration, keyUse: mismatchOuterUse))).ConfigureAwait(false);
            if (decrypts != mismatchOuterDecryptsBefore + 1) throw new Exception("Hosted provider unwrap outer-key mismatch did not reach kms.DecryptAsync.");
            AssertBufferZeroed(lastDecryptPlaintextBuffer, "Hosted provider outer-key plaintext buffer was not zeroed after mismatch refusal.");

            // Hosted provider unwrap must fail closed when KMS DecryptResponse.KeyId mismatches on tenant KEK decrypt.
            var mismatchKekUse = new CustodyBindingKeyUseV1("lease-hosted-mismatch-kek", "delivery-hosted-mismatch-kek", "recipient", "transport", hostedRegistration.OpaqueWrappedKeyReference);
            int mismatchKekDecryptsBefore = decrypts;
            decryptKeyIdOverride = arn => arn == tenantKekConfig.ProtectorArn ? foreignArn : arn;
            await Refused(() => fixture.Call(fixture.Request("unwrap", hostedRegistration, keyUse: mismatchKekUse))).ConfigureAwait(false);
            if (decrypts != mismatchKekDecryptsBefore + 2) throw new Exception("Hosted provider unwrap KEK mismatch did not reach kms.DecryptAsync.");
            AssertBufferZeroed(lastDecryptPlaintextBuffer, "Hosted provider KEK plaintext buffer was not zeroed after mismatch refusal.");

            // Hosted provider wrap must fail closed when KMS DecryptResponse.KeyId mismatches on tenant KEK decrypt (without calling EncryptAsync).
            int mismatchWrapEncryptsBefore = encrypts, mismatchWrapDecryptsBefore = decrypts;
            decryptKeyIdOverride = _ => foreignArn;
            await Refused(() => fixture.Call(fixture.Wrap("hosted-aws-mismatch", "hosted-mismatch-object"))).ConfigureAwait(false);
            if (decrypts != mismatchWrapDecryptsBefore + 1 || encrypts != mismatchWrapEncryptsBefore)
                throw new Exception("Hosted provider wrap KEK mismatch did not fail at AwsKeyAccess.DecryptAsync before encryption.");
            AssertBufferZeroed(lastDecryptPlaintextBuffer, "Hosted provider wrap KEK plaintext buffer was not zeroed after mismatch refusal.");
            decryptKeyIdOverride = null;

            // Existing DescribeKeyAsync identity substitution must still fail BEFORE native EncryptAsync/DecryptAsync.
            int beforeSubstituteEncrypts = encrypts, beforeSubstituteDecrypts = decrypts;
            substitute = true;
            await Refused(() => epochs.EncryptOuterKeyAsync("e2", "tenant", Fixture.Root, default)).ConfigureAwait(false);
            await Refused(() => keys.ReadTenantKekAsync("tenant", "kek", default)).ConfigureAwait(false);
            substitute = false;
            if (encrypts != beforeSubstituteEncrypts || decrypts != beforeSubstituteDecrypts)
                throw new Exception("Substituted DescribeKey identity reached native encryption or decryption.");

            int beforePendingDecrypts = decrypts;
            await epochs.ScheduleSourceCutAsync("e1", "tenant", default).ConfigureAwait(false);
            await Refused(() => keys.ReadOuterKeyAsync(registration, default)).ConfigureAwait(false);
            if (schedules != 1 || !pending.Contains(e1.KeyArn) || decrypts != beforePendingDecrypts)
                throw new Exception("Scheduling was replayed or pending-deletion identity reached native decryption.");
        }
        finally { CryptographicOperations.ZeroMemory(tenantKek); foreach (var key in native.Values) CryptographicOperations.ZeroMemory(key.Key); }
        return;

        Dictionary<string,string> Context(string arn) {
            var epoch = profile.Epochs.SingleOrDefault(e => e.KeyArn == arn);
            if (epoch is not null) return Outer(epoch.TenantId, epoch.OpaqueId);
            var k = profile.Keks.Single(k => k.ProtectorArn == arn); return Kek(k.TenantId,k.Version);
        }
        void ExactContext(string arn, Dictionary<string,string> actual) {
            var expected = Context(arn);
            if (actual.Count != expected.Count || expected.Any(p => !actual.TryGetValue(p.Key,out var value) || value != p.Value))
                throw new Exception("Native encryption context changed or omitted exact identity.");
        }
        byte[] Aad(Dictionary<string,string> context) => JsonSerializer.SerializeToUtf8Bytes(new SortedDictionary<string,string>(context,StringComparer.Ordinal));
        byte[] Encrypt(string arn, byte[] bytes, Dictionary<string,string> context) {
            byte[] nonce = RandomNumberGenerator.GetBytes(12), ciphertext = new byte[bytes.Length], tag = new byte[16];
            using var aes = new AesGcm(native[arn].Key,16); aes.Encrypt(nonce,bytes,ciphertext,tag,Aad(context)); return nonce.Concat(ciphertext).Concat(tag).ToArray();
        }
        byte[] Decrypt(string arn, MemoryStream stream, Dictionary<string,string> context) {
            byte[] bytes = stream.ToArray(), result = new byte[bytes.Length-28]; using var aes = new AesGcm(native[arn].Key,16);
            aes.Decrypt(bytes.AsSpan(0,12),bytes.AsSpan(12,result.Length),bytes.AsSpan(12+result.Length,16),result,Aad(context)); return result;
        }
        Task<DescribeKeyResponse> Describe(DescribeKeyRequest request) => Task.FromResult(new DescribeKeyResponse { KeyMetadata = new() {
            Arn = request.KeyId, KeyId = substitute ? "substituted-key-id" : native[request.KeyId].Id, Origin = OriginType.AWS_KMS,
            MultiRegion = false, KeySpec = KeySpec.SYMMETRIC_DEFAULT, KeyUsage = KeyUsageType.ENCRYPT_DECRYPT,
            KeyState = pending.Contains(request.KeyId) ? KeyState.PendingDeletion : KeyState.Enabled } });
        Task<EncryptResponse> EncryptRequest(EncryptRequest request) {
            ExactContext(request.KeyId,request.EncryptionContext); encrypts++;
            if (request.EncryptionAlgorithm != EncryptionAlgorithmSpec.SYMMETRIC_DEFAULT) throw new Exception("Wrong native encryption algorithm.");
            return Task.FromResult(new EncryptResponse { KeyId = encryptKeyIdOverride is not null ? encryptKeyIdOverride(request.KeyId) : request.KeyId,
                CiphertextBlob = new MemoryStream(Encrypt(request.KeyId,request.Plaintext.ToArray(),request.EncryptionContext)) });
        }
        Task<DecryptResponse> DecryptRequest(DecryptRequest request) {
            ExactContext(request.KeyId,request.EncryptionContext); decrypts++;
            if (request.EncryptionAlgorithm != EncryptionAlgorithmSpec.SYMMETRIC_DEFAULT) throw new Exception("Wrong native decryption algorithm.");
            byte[] plain = Decrypt(request.KeyId,request.CiphertextBlob,request.EncryptionContext);
            MemoryStream? stream;
            if (decryptPlaintextOverride is not null)
            {
                CryptographicOperations.ZeroMemory(plain);
                lastDecryptPlaintextBuffer = null;
                stream = decryptPlaintextOverride(plain);
            }
            else
            {
                lastDecryptPlaintextBuffer = plain;
                stream = new MemoryStream(plain, 0, plain.Length, writable: true, publiclyVisible: true);
            }
            return Task.FromResult(new DecryptResponse { KeyId = decryptKeyIdOverride is not null ? decryptKeyIdOverride(request.KeyId) : request.KeyId, Plaintext = stream });
        }
        Task<ReEncryptResponse> Copy(ReEncryptRequest request) {
            ExactContext(request.SourceKeyId,request.SourceEncryptionContext); ExactContext(request.DestinationKeyId,request.DestinationEncryptionContext); copies++;
            byte[] plain = Decrypt(request.SourceKeyId,request.CiphertextBlob,request.SourceEncryptionContext);
            try { return Task.FromResult(new ReEncryptResponse {
                SourceKeyId = reencryptSourceKeyIdOverride is not null ? reencryptSourceKeyIdOverride(request.SourceKeyId) : request.SourceKeyId,
                KeyId = reencryptDestinationKeyIdOverride is not null ? reencryptDestinationKeyIdOverride(request.DestinationKeyId) : request.DestinationKeyId,
                CiphertextBlob = new MemoryStream(Encrypt(request.DestinationKeyId,plain,request.DestinationEncryptionContext)) }); }
            finally { CryptographicOperations.ZeroMemory(plain); }
        }
        Task<ScheduleKeyDeletionResponse> Schedule(ScheduleKeyDeletionRequest request) {
            if (request.PendingWindowInDays != 7) throw new Exception("Native source cut changed deletion interval.");
            schedules++; pending.Add(request.KeyId); return Task.FromResult(new ScheduleKeyDeletionResponse { KeyId = request.KeyId, KeyState = KeyState.PendingDeletion });
        }
    }
    private static void AssertBufferZeroed(byte[]? buffer, string message)
    {
        if (buffer is null || buffer.Any(b => b != 0)) throw new Exception(message);
    }
    private static async Task Refused(Func<Task> action) { try { await action().ConfigureAwait(false); } catch (AuthorityUnavailableException) { return; } throw new Exception("Substituted native key was accepted."); }
}
