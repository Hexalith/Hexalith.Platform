using System.Text.Json.Nodes;
using Hexalith.Platform.Secrets.Custody;
using Hexalith.Platform.Secrets.Inventory;
using Hexalith.Platform.Secrets.Runtime;

WebApplicationBuilder builder = WebApplication.CreateBuilder(args);
builder.WebHost.ConfigureKestrel(options => options.Limits.MaxRequestBodySize = 64 * 1024);
SecretsRuntimeConfiguration runtime = SecretsRuntimeConfiguration.Load(builder.Configuration["Custody:RuntimeReferenceFile"]!)
    ?? throw new InvalidOperationException("A valid public runtime reference is required.");
JsonArray permitted = [];
builder.Services.AddSingleton<IHostedService>(new PermittedReferencesStartup(
    builder.Configuration["Custody:PermittedReferencesFile"], permitted, new PermittedReferencesFileReader()));
var workload = new InventoryWorkloadToken(builder.Configuration);
HttpClient transport = CustodyDaprEndpoint.AddDaprTransport(builder.Services, builder.Configuration);
var invoker = new AuthenticatedSecretsInvoker(transport, workload, () => builder.Configuration["DAPR_API_TOKEN"]);
CustodyHttp.AddAuthentication(builder.Services, builder.Configuration);
CustodyBinding binding = CustodyBinding.Compose(builder.Services, runtime, invoker,
    permitted, () => workload.Configured);
builder.Services.AddSingleton(binding);
WebApplication app = builder.Build();
CustodyHttp.Map(app, binding);
await app.RunAsync();
