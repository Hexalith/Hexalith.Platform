#if HEXALITH_WORKS_REGISTRY
using Hexalith.EventStore.Contracts.Authorization;
using Hexalith.EventStore.Contracts.Problems;
using Hexalith.EventStore.ErrorHandling;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Hexalith.Works.Contracts.Commands;

using Microsoft.AspNetCore.Diagnostics;
using Microsoft.AspNetCore.Http;
using Microsoft.AspNetCore.Mvc;
using Microsoft.Extensions.Configuration;
using Microsoft.Extensions.Logging;

/// <summary>Reports the gateway's internal-route refusal without disclosing any caller or command data.</summary>
internal sealed partial class WorksRegistryDenialHandler(IConfiguration configuration, ILogger<WorksRegistryDenialHandler> logger)
    : IExceptionHandler
{
    /// <inheritdoc/>
    public async ValueTask<bool> TryHandleAsync(HttpContext context, Exception exception, CancellationToken cancellationToken)
    {
        // The SDK rejects this internal operation before domain admission. Leave authentication,
        // tenant, RBAC, availability and all other failures to their original SDK handlers.
        if (exception is not CommandAuthorizationException
            {
                Domain: "work", MessageType: nameof(SpawnChild),
                ReasonCode: AuthorizationFailureReason.InsufficientPermission,
                Reason: "The authenticated surface cannot invoke this operation."
            } denial || string.IsNullOrEmpty(denial.TenantId)
            || denial.TenantId != configuration["Platform:Works:SyntheticTenantId"]
            || RouteCatalogSurfacePolicy.Surface(context.User) != "ui"
            || !HttpMethods.IsPost(context.Request.Method) || context.Request.Path != "/api/v1/commands"
            || context.Response.HasStarted || context.RequestAborted.IsCancellationRequested)
            return false;

        LogDenied(logger);
        var problem = new ProblemDetails
        {
            Type = ProblemTypeUris.Forbidden,
            Title = "Authorization denied",
            Status = StatusCodes.Status403Forbidden,
            Extensions =
            {
                ["code"] = "authorization_denied",
                ["category"] = "authorization_denied",
                ["retryable"] = false,
                ["details"] = new { visibility = "metadata_only", boundary = "gateway" },
            },
        };
        context.Response.StatusCode = StatusCodes.Status403Forbidden;
        await context.Response.WriteAsJsonAsync(problem, (System.Text.Json.JsonSerializerOptions?)null,
            "application/problem+json", cancellationToken).ConfigureAwait(false);
        return true;
    }

    [LoggerMessage(EventId = 4251, Level = LogLevel.Warning, Message = "Works Registry gateway denied internal SpawnChild on the UI surface.")]
    private static partial void LogDenied(ILogger logger);
}
#endif
