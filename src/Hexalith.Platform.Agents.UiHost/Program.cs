using Hexalith.Platform.Agents.UiHost;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.AddPlatformAgentsUiHost();

WebApplication app = builder.Build();
app.UsePlatformAgentsUiHost();
app.Run();

/// <summary>Entry point class for test host composition.</summary>
public partial class Program;
