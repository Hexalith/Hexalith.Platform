using Hexalith.Platform.Agents.Host;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.AddPlatformAgentsHost();

WebApplication app = builder.Build();
app.UsePlatformAgentsHost();
app.Run();

/// <summary>Entry point class for test host composition.</summary>
public partial class Program;
