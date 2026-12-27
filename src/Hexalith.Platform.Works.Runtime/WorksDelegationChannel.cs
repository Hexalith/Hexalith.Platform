using System.Buffers.Binary;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;

using Hexalith.EventStore.Client.Reminders;
using Hexalith.EventStore.Contracts.Effects;

namespace Hexalith.Platform.Works.Runtime;

/// <summary>One bounded exchange on the private same-user channel of a single Development run.</summary>
public static class WorksDelegationChannel
{
    /// <summary>Derives the run's pipe name. The name is never used as proof of identity.</summary>
    public static string Name(string directory)
    {
        if (!Path.IsPathFullyQualified(directory) || !Directory.Exists(directory)
            || new DirectoryInfo(directory).LinkTarget is not null)
            throw new InvalidOperationException("Works delegation workspace is unavailable.");
        return "works-" + Convert.ToHexStringLower(SHA256.HashData(Encoding.UTF8.GetBytes(directory)))[..32];
    }

    /// <summary>Derives the only possible Registry purpose and rejects changed receipt keys.</summary>
    public static bool Allows(ReminderDelegationRequest request, string tenant)
    {
        ArgumentNullException.ThrowIfNull(request);
        if (request is not { Workload: WorksTrustedEffectPolicy.WorksWorkload,
            Submission: { CommandPayload.Length: > 0, Identity: { EffectKind: EffectKindCatalog.Registry,
                SourceEnvelopeSequence: > 0, Ordinal: EffectKindCatalog.PrimaryTargetOrdinal } id } effect }
            || id.Tenant != tenant || string.IsNullOrWhiteSpace(request.CausationId)
            || effect.IdempotencyKey != effect.MessageId || effect.MessageId != EffectIdentityCodec.ComputeMessageId(id))
            return false;

        bool fromRegistry = id.SourceDomain == "work-tree" && id.SourceAggregate == "registry";
        if (id.TargetDomain == "work-tree" && id.TargetAggregate != "registry") return false;
        string? purpose = effect.CommandType switch
        {
            "RecordChildConflict" when fromRegistry => WorksTrustedEffectPolicy.RegistryConflictPurpose,
            "AdmitChild" when fromRegistry => WorksTrustedEffectPolicy.RegistryAdmitPurpose,
            "ReserveWorkTreeEdge" when id.SourceDomain == "work" => WorksTrustedEffectPolicy.RegistryReservePurpose,
            "AuthorizeChildCreation" when fromRegistry => WorksTrustedEffectPolicy.RegistryAuthorizePurpose,
            "CreateWorkItem" when fromRegistry => WorksTrustedEffectPolicy.RegistryChildCreatePurpose,
            "AttachWorkTreeEdge" when id.SourceDomain == "work" => WorksTrustedEffectPolicy.RegistryAttachPurpose,
            "SpawnChild" when fromRegistry => WorksTrustedEffectPolicy.RegistryBookkeepingPurpose,
            _ => null,
        };
        return request.Purpose == purpose
            && WorksTrustedEffectPolicy.IsAllowed(request.Workload, purpose, id.TargetDomain, effect.CommandType);
    }

    /// <summary>Writes one size-limited frame. No frame or credential is persisted.</summary>
    public static async Task WriteAsync<T>(Stream stream, T value, int limit, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(stream);
        byte[] body = JsonSerializer.SerializeToUtf8Bytes(value);
        if (body.Length > limit) throw new InvalidDataException("Delegation frame exceeds budget.");
        byte[] header = new byte[4];
        BinaryPrimitives.WriteInt32BigEndian(header, body.Length);
        await stream.WriteAsync(header, token).ConfigureAwait(false);
        await stream.WriteAsync(body, token).ConfigureAwait(false);
    }

    /// <summary>Reads one complete frame within the caller's deadline.</summary>
    public static async Task<T?> ReadAsync<T>(Stream stream, int limit, CancellationToken token)
    {
        ArgumentNullException.ThrowIfNull(stream);
        byte[] header = new byte[4];
        await stream.ReadExactlyAsync(header, token).ConfigureAwait(false);
        int size = BinaryPrimitives.ReadInt32BigEndian(header);
        if (size <= 0 || size > limit) throw new InvalidDataException("Invalid delegation frame.");
        byte[] body = new byte[size];
        await stream.ReadExactlyAsync(body, token).ConfigureAwait(false);
        return JsonSerializer.Deserialize<T>(body);
    }
}
