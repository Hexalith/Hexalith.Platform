#!/usr/bin/env dotnet
#:sdk Aspire.AppHost.Sdk@17.0.2
#:property ManagePackageVersionsCentrally=false
#:property RuntimeFrameworkVersion=11.0.0
#:property SuppressAspireAppHostSdkObsoleteWarning=true
#:package Aspire.Hosting.Docker@17.0.2
#:package Aspire.Hosting.Kubernetes@17.0.2
#:package Aspire.Hosting.Redis@17.0.2
#:package Aspire.Hosting.Keycloak@17.0.2-preview.1.26615.6
#:package CommunityToolkit.Aspire.Hosting.Dapr@17.0.0-preview.1.261120-0454
#:package Microsoft.Extensions.Hosting@11.0.1
#:package Microsoft.Extensions.Http@11.0.1
#:package System.Text.Json@11.0.1
#:package Microsoft.Bcl.Cryptography@11.0.1
#:package System.Security.Cryptography.Pkcs@11.0.1
#:package Microsoft.IdentityModel.Tokens@8.26.0
#:package Microsoft.IdentityModel.JsonWebTokens@8.26.0
#:package Microsoft.IdentityModel.Protocols.OpenIdConnect@8.26.0
#:project src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj
using Aspire.Hosting;
using Hexalith.Platform.Composition;

var builder = DistributedApplication.CreateBuilder(args);
using var acceptedLaunch = AgentsHostComposition.OwnLaunch(builder);
PlatformAppModel.ComposeEntry(builder, validateAmbientDaprTools: true);
using var application = acceptedLaunch.Build();
application.Run();
