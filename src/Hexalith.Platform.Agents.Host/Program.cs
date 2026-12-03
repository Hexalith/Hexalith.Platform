using Dapr.Client;
using Hexalith.Platform.Agents.Host;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
PlatformAgentsOwningProcessBootstrap? owningProcess = PlatformAgentsOwningProcessBootstrap.Load(builder.Configuration);
using DaprClient? privateClient = owningProcess is null ? null : new DaprClientBuilder().Build();
if (owningProcess is null)
{
    builder.AddPlatformAgentsHost();
}
else
{
    owningProcess.Configure(builder, privateClient!);
}

WebApplication app = builder.Build();
app.UsePlatformAgentsHost();
app.Run();

/// <summary>Entry point class for test host composition.</summary>
public partial class Program;
