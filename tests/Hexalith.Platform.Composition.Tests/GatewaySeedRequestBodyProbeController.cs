namespace Hexalith.Platform.Composition.Tests;

using System.Text.Json;
using Hexalith.EventStore.ServiceDefaults.Authentication;
using Microsoft.AspNetCore.Authorization;
using Microsoft.AspNetCore.Mvc;

/// <summary>Provides a body-reading action in the Kestrel request-boundary fixture.</summary>
[ApiController]
[Authorize(Policy = EventStoreWorkloadAuthenticationDefaults.SidecarChannelPolicy)]
public sealed class GatewaySeedRequestBodyProbeController : ControllerBase
{
    /// <summary>Gets the test-only route.</summary>
    internal const string Path = "/gateway-seed-request-body-probe";

    /// <summary>Returns a bad request after JSON model binding reads the body.</summary>
    /// <param name="_">The JSON body consumed by MVC.</param>
    [HttpPost(Path)]
    public IActionResult Read([FromBody] JsonElement _) => BadRequest();
}
