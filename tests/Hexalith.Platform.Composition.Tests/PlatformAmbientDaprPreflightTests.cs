namespace Hexalith.Platform.Composition.Tests;

using System.Diagnostics;
using System.Text.Json.Nodes;
using Aspire.Hosting;
using Aspire.Hosting.ApplicationModel;
using CommunityToolkit.Aspire.Hosting.Dapr;
using Hexalith.Builds.Tooling.Runtime;
using Hexalith.Builds.Tooling.Workspace;
using Microsoft.Extensions.DependencyInjection;
using Microsoft.Extensions.Hosting;
using Shouldly;

[Collection("Platform file entry")]
public sealed class PlatformAmbientDaprPreflightTests
{
    private static string Root => PlatformTestRepository.Root;

    private static string ExpectedCli => CompositionToolchainPins.DaprCliVersion;

    private static string ExpectedRuntime => CompositionToolchainPins.DaprRuntimeVersion;

    private static string DaprdFileName => OperatingSystem.IsWindows() ? "daprd.exe" : "daprd";

    private static string MismatchedVersion(string expected, string preferred)
        => string.Equals(expected, preferred, StringComparison.Ordinal) ? "99.99.99" : preferred;

    private static string MatchingCliOutput()
        => $"CLI version: {ExpectedCli}\nRuntime version: {ExpectedRuntime}\n";

    [Fact]
    public void ResolveSelectedDaprHomeHonorsPrecedenceAndTreatsWhitespaceAsUnset()
    {
        using DaprHomeEnvScope envScope = new("   ");
        PlatformAmbientDaprPreflight.ResolveSelectedDaprHome().ShouldBeNull();
        PlatformAmbientDaprPreflight.ResolveSelectedDaprHome("   ").ShouldBeNull();
        PlatformAmbientDaprPreflight.ResolveSelectedDaprHome("/pinned/run-plan").ShouldBe("/pinned/run-plan");

        Environment.SetEnvironmentVariable("HEXALITH_DAPR_HOME", "/pinned/env");
        PlatformAmbientDaprPreflight.ResolveSelectedDaprHome().ShouldBe("/pinned/env");
        PlatformAmbientDaprPreflight.ResolveSelectedDaprHome("   ").ShouldBe("/pinned/env");
        PlatformAmbientDaprPreflight.ResolveSelectedDaprHome("/pinned/run-plan").ShouldBe("/pinned/run-plan");
    }

    [Theory]
    [InlineData("/pinned/dapr-home")]
    [InlineData(null)]
    public void ValidateIfAmbientSkipsProbesWhenRunnerOwned(string? selectedDaprHome)
    {
        int probes = 0;
        int existsCalls = 0;

        PlatformAmbientDaprPreflight.ValidateIfAmbient(
            validateAmbientDaprTools: true,
            isRunMode: true,
            selectedDaprHome: selectedDaprHome,
            ambientDaprHome: "/ambient/home",
            probeRunner: (_, _, _) =>
            {
                probes++;
                return Task.FromResult(new CompositionProcessResult(false, -1, string.Empty, false));
            },
            fileExists: _ =>
            {
                existsCalls++;
                return false;
            },
            isRunnerOwned: true);

        probes.ShouldBe(0);
        existsCalls.ShouldBe(0);
    }

    [Fact]
    public void ValidateIfAmbientAttestsSelectedNativeRuntimeWhenDirectRunHasSelectedDaprHome()
    {
        string selectedHome = Path.Combine(Path.GetTempPath(), "selected-dapr-match-" + Guid.NewGuid().ToString("N"));
        string expectedDaprd = Path.Combine(selectedHome, ".dapr", "bin", DaprdFileName);
        List<(ProcessStartInfo Start, TimeSpan Timeout)> calls = [];
        List<string> checkedFiles = [];

        PlatformAmbientDaprPreflight.ValidateIfAmbient(
            validateAmbientDaprTools: true,
            isRunMode: true,
            selectedDaprHome: selectedHome,
            ambientDaprHome: "/ambient/home",
            probeRunner: (start, timeout, _) =>
            {
                calls.Add((start, timeout));
                return Task.FromResult(new CompositionProcessResult(true, 0, ExpectedRuntime + "\n", false));
            },
            fileExists: path =>
            {
                checkedFiles.Add(path);
                return string.Equals(path, expectedDaprd, StringComparison.Ordinal);
            },
            isRunnerOwned: false);

        checkedFiles.ShouldBe([expectedDaprd]);
        calls.Count.ShouldBe(1);
        calls[0].Start.FileName.ShouldBe(expectedDaprd);
        calls[0].Start.ArgumentList.ShouldBe(["--version"]);
        calls[0].Timeout.ShouldBe(TimeSpan.FromSeconds(20));
    }

    [Theory]
    [InlineData("missing")]
    [InlineData("mismatch")]
    [InlineData("empty")]
    [InlineData("unparseable")]
    [InlineData("not-started")]
    [InlineData("non-zero")]
    [InlineData("timed-out")]
    public void ValidateIfAmbientRefusesSelectedNativeRuntimeFailures(string mode)
    {
        string selectedHome = Path.Combine(Path.GetTempPath(), "selected-daprd-failure-" + Guid.NewGuid().ToString("N"));
        string expectedDaprd = Path.Combine(selectedHome, ".dapr", "bin", DaprdFileName);
        string wrongRuntime = MismatchedVersion(ExpectedRuntime, "1.19.3");
        int daprdCalls = 0;

        InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
            PlatformAmbientDaprPreflight.ValidateIfAmbient(
                validateAmbientDaprTools: true,
                isRunMode: true,
                selectedDaprHome: selectedHome,
                ambientDaprHome: "/ambient/home",
                probeRunner: (start, _, _) =>
                {
                    start.FileName.ShouldBe(expectedDaprd);
                    daprdCalls++;
                    return Task.FromResult(mode switch
                    {
                        "mismatch" => new CompositionProcessResult(true, 0, wrongRuntime + "\n", false),
                        "empty" => new CompositionProcessResult(true, 0, "   \n", false),
                        "unparseable" => new CompositionProcessResult(true, 0, "not-a-semver-output\n", false),
                        "not-started" => new CompositionProcessResult(false, -1, string.Empty, false)
                        {
                            StartFailure = new CompositionProcessStartFailure(CompositionProcessStartFailureKind.Win32, 13),
                        },
                        "non-zero" => new CompositionProcessResult(true, 5, string.Empty, false),
                        _ => new CompositionProcessResult(true, -1, string.Empty, true),
                    });
                },
                fileExists: _ => mode != "missing",
                isRunnerOwned: false));

        failure.Data.Contains(PlatformAmbientDaprPreflight.ExceptionMarker).ShouldBeTrue();
        failure.Message.ShouldContain("Selected Dapr native runtime");
        failure.Message.ShouldContain(expectedDaprd);
        failure.Message.ShouldContain(ExpectedRuntime);
        failure.Message.ShouldContain("HEXALITH_DAPR_HOME");

        if (mode == "missing")
        {
            daprdCalls.ShouldBe(0);
            failure.Message.ShouldContain("not found");
        }
        else
        {
            daprdCalls.ShouldBe(1);
            if (mode == "mismatch")
            {
                failure.Message.ShouldContain(wrongRuntime);
            }
            else if (mode == "empty")
            {
                failure.Message.ShouldContain("<empty>");
            }
            else if (mode == "unparseable")
            {
                failure.Message.ShouldContain("not-a-semver-output");
            }
            else if (mode == "not-started")
            {
                failure.Message.ShouldContain("failed to start");
            }
            else if (mode == "non-zero")
            {
                failure.Message.ShouldContain("exited with code 5");
            }
            else
            {
                failure.Message.ShouldContain("timed out");
            }
        }
    }

    [Fact]
    public async Task ValidateIfAmbientAttestsRealSelectedDaprdExecutableAsync()
    {
        if (OperatingSystem.IsWindows())
        {
            return;
        }

        string selectedHome = Path.Combine(Path.GetTempPath(), "selected-daprd-real-" + Guid.NewGuid().ToString("N"));
        string binDir = Path.Combine(selectedHome, ".dapr", "bin");
        string daprdPath = Path.Combine(binDir, "daprd");
        string wrongRuntime = MismatchedVersion(ExpectedRuntime, "1.19.3");

        try
        {
            // Missing binary fails closed against the real filesystem.
            InvalidDataException missing = Should.Throw<InvalidDataException>(() =>
                PlatformAmbientDaprPreflight.ValidateIfAmbient(
                    validateAmbientDaprTools: true,
                    isRunMode: true,
                    selectedDaprHome: selectedHome,
                    isRunnerOwned: false));
            missing.Message.ShouldContain(daprdPath);
            missing.Message.ShouldContain("not found");

            Directory.CreateDirectory(binDir);
            File.WriteAllText(daprdPath, $"#!/bin/sh\nprintf '%s\\n' '{ExpectedRuntime}'\n");
            File.SetUnixFileMode(daprdPath, UnixFileMode.UserRead | UnixFileMode.UserWrite | UnixFileMode.UserExecute);

            Should.NotThrow(() =>
                PlatformAmbientDaprPreflight.ValidateIfAmbient(
                    validateAmbientDaprTools: true,
                    isRunMode: true,
                    selectedDaprHome: selectedHome,
                    isRunnerOwned: false));

            File.WriteAllText(daprdPath, $"#!/bin/sh\nprintf '%s\\n' '{wrongRuntime}'\n");
            InvalidDataException mismatch = Should.Throw<InvalidDataException>(() =>
                PlatformAmbientDaprPreflight.ValidateIfAmbient(
                    validateAmbientDaprTools: true,
                    isRunMode: true,
                    selectedDaprHome: selectedHome,
                    isRunnerOwned: false));
            mismatch.Message.ShouldContain(daprdPath);
            mismatch.Message.ShouldContain(ExpectedRuntime);
            mismatch.Message.ShouldContain(wrongRuntime);
        }
        finally
        {
            await CompositionWorkspace.TryDeleteAsync(selectedHome, CancellationToken.None);
        }
    }

    [Theory]
    [InlineData(false, true)]
    [InlineData(true, false)]
    [InlineData(false, false)]
    public void ValidateIfAmbientSkipsProbesWhenDisabledOrNotInRunMode(bool validateAmbientDaprTools, bool isRunMode)
    {
        int probes = 0;
        int existsCalls = 0;

        PlatformAmbientDaprPreflight.ValidateIfAmbient(
            validateAmbientDaprTools: validateAmbientDaprTools,
            isRunMode: isRunMode,
            selectedDaprHome: null,
            ambientDaprHome: "/ambient/home",
            probeRunner: (_, _, _) =>
            {
                probes++;
                return Task.FromResult(new CompositionProcessResult(false, -1, string.Empty, false));
            },
            fileExists: _ =>
            {
                existsCalls++;
                return false;
            });

        probes.ShouldBe(0);
        existsCalls.ShouldBe(0);
    }

    [Fact]
    public void ValidateIfAmbientSucceedsWhenAmbientCliAndDaprdMatchCatalog()
    {
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-dapr-match-" + Guid.NewGuid().ToString("N"));
        string expectedDaprd = Path.Combine(ambientHome, ".dapr", "bin", DaprdFileName);
        List<(ProcessStartInfo Start, TimeSpan Timeout)> calls = [];
        List<string> checkedFiles = [];

        PlatformAmbientDaprPreflight.ValidateIfAmbient(
            validateAmbientDaprTools: true,
            isRunMode: true,
            selectedDaprHome: null,
            ambientDaprHome: ambientHome,
            probeRunner: (start, timeout, _) =>
            {
                calls.Add((start, timeout));
                if (start.FileName == "dapr")
                {
                    return Task.FromResult(new CompositionProcessResult(true, 0, MatchingCliOutput(), false));
                }

                return Task.FromResult(new CompositionProcessResult(true, 0, ExpectedRuntime + "\n", false));
            },
            fileExists: path =>
            {
                checkedFiles.Add(path);
                return string.Equals(path, expectedDaprd, StringComparison.Ordinal);
            });

        calls.Count.ShouldBe(2);
        calls[0].Start.FileName.ShouldBe("dapr");
        calls[0].Start.ArgumentList.ShouldBe(["--version"]);
        calls[0].Start.Environment[CompositionEnvironment.DaprRuntimePath].ShouldBe(ambientHome);
        calls[0].Timeout.ShouldBe(TimeSpan.FromSeconds(20));

        checkedFiles.ShouldBe([expectedDaprd]);
        calls[1].Start.FileName.ShouldBe(expectedDaprd);
        calls[1].Start.ArgumentList.ShouldBe(["--version"]);
        calls[1].Timeout.ShouldBe(TimeSpan.FromSeconds(20));
    }

    [Fact]
    public void ValidateIfAmbientRefusesCliVersionMismatch()
    {
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-dapr-cli-mismatch");
        string wrongCli = MismatchedVersion(ExpectedCli, "1.18.2");
        int calls = 0;

        InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
            PlatformAmbientDaprPreflight.ValidateIfAmbient(
                validateAmbientDaprTools: true,
                isRunMode: true,
                selectedDaprHome: null,
                ambientDaprHome: ambientHome,
                probeRunner: (_, _, _) =>
                {
                    calls++;
                    return Task.FromResult(new CompositionProcessResult(
                        true,
                        0,
                        $"CLI version: {wrongCli}\nRuntime version: {ExpectedRuntime}\n",
                        false));
                },
                fileExists: _ => true));

        calls.ShouldBe(1);
        failure.Data.Contains(PlatformAmbientDaprPreflight.ExceptionMarker).ShouldBeTrue();
        failure.Message.ShouldContain(ExpectedCli);
        failure.Message.ShouldContain(wrongCli);
        failure.Message.ShouldContain("HEXALITH_DAPR_HOME");
    }

    [Theory]
    [InlineData("1.19.3")]
    [InlineData("n/a")]
    public void ValidateIfAmbientRefusesRuntimeVersionMismatchFromDaprCli(string observedRuntimeRaw)
    {
        string observedRuntime = observedRuntimeRaw == "n/a" ? "n/a" : MismatchedVersion(ExpectedRuntime, observedRuntimeRaw);
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-dapr-runtime-mismatch");
        int calls = 0;

        InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
            PlatformAmbientDaprPreflight.ValidateIfAmbient(
                validateAmbientDaprTools: true,
                isRunMode: true,
                selectedDaprHome: null,
                ambientDaprHome: ambientHome,
                probeRunner: (_, _, _) =>
                {
                    calls++;
                    return Task.FromResult(new CompositionProcessResult(
                        true,
                        0,
                        $"CLI version: {ExpectedCli}\nRuntime version: {observedRuntime}\n",
                        false));
                },
                fileExists: _ => true));

        calls.ShouldBe(1);
        failure.Data.Contains(PlatformAmbientDaprPreflight.ExceptionMarker).ShouldBeTrue();
        failure.Message.ShouldContain(ExpectedRuntime);
        failure.Message.ShouldContain(observedRuntime);
        failure.Message.ShouldContain("HEXALITH_DAPR_HOME");
    }

    [Theory]
    [InlineData("not-started", "failed to start")]
    [InlineData("non-zero", "exited with code 7")]
    [InlineData("timed-out", "timed out")]
    public void ValidateIfAmbientRefusesDaprCliProcessFailure(string mode, string expectedFragment)
    {
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-dapr-cli-failure");
        CompositionProcessResult cliResult = mode switch
        {
            "not-started" => new CompositionProcessResult(false, -1, string.Empty, false)
            {
                StartFailure = new CompositionProcessStartFailure(CompositionProcessStartFailureKind.Win32, 2),
            },
            "non-zero" => new CompositionProcessResult(true, 7, string.Empty, false),
            _ => new CompositionProcessResult(true, -1, string.Empty, true),
        };

        InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
            PlatformAmbientDaprPreflight.ValidateIfAmbient(
                validateAmbientDaprTools: true,
                isRunMode: true,
                selectedDaprHome: null,
                ambientDaprHome: ambientHome,
                probeRunner: (_, _, _) => Task.FromResult(cliResult),
                fileExists: _ => true));

        failure.Data.Contains(PlatformAmbientDaprPreflight.ExceptionMarker).ShouldBeTrue();
        failure.Message.ShouldContain(expectedFragment);
        failure.Message.ShouldContain(ExpectedCli);
        failure.Message.ShouldContain(ExpectedRuntime);
        failure.Message.ShouldContain("HEXALITH_DAPR_HOME");
    }

    [Theory]
    [InlineData("missing")]
    [InlineData("mismatch")]
    [InlineData("not-started")]
    [InlineData("non-zero")]
    [InlineData("timed-out")]
    public void ValidateIfAmbientRefusesMissingOrIncompatibleDaprdBinary(string mode)
    {
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-daprd-failure");
        string expectedDaprd = Path.Combine(ambientHome, ".dapr", "bin", DaprdFileName);
        string wrongRuntime = MismatchedVersion(ExpectedRuntime, "1.19.3");
        int daprdCalls = 0;

        InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
            PlatformAmbientDaprPreflight.ValidateIfAmbient(
                validateAmbientDaprTools: true,
                isRunMode: true,
                selectedDaprHome: null,
                ambientDaprHome: ambientHome,
                probeRunner: (start, _, _) =>
                {
                    if (start.FileName == "dapr")
                    {
                        return Task.FromResult(new CompositionProcessResult(true, 0, MatchingCliOutput(), false));
                    }

                    daprdCalls++;
                    return Task.FromResult(mode switch
                    {
                        "mismatch" => new CompositionProcessResult(true, 0, wrongRuntime + "\n", false),
                        "not-started" => new CompositionProcessResult(false, -1, string.Empty, false),
                        "non-zero" => new CompositionProcessResult(true, 3, string.Empty, false),
                        _ => new CompositionProcessResult(true, -1, string.Empty, true),
                    });
                },
                fileExists: _ => mode != "missing"));

        failure.Data.Contains(PlatformAmbientDaprPreflight.ExceptionMarker).ShouldBeTrue();
        failure.Message.ShouldContain(expectedDaprd);
        failure.Message.ShouldContain(ExpectedRuntime);
        failure.Message.ShouldContain("HEXALITH_DAPR_HOME");

        if (mode == "missing")
        {
            daprdCalls.ShouldBe(0);
            failure.Message.ShouldContain("not found");
        }
        else
        {
            daprdCalls.ShouldBe(1);
            if (mode == "mismatch")
            {
                failure.Message.ShouldContain(wrongRuntime);
            }
            else if (mode == "not-started")
            {
                failure.Message.ShouldContain("failed to start");
            }
            else if (mode == "non-zero")
            {
                failure.Message.ShouldContain("exited with code 3");
            }
            else
            {
                failure.Message.ShouldContain("timed out");
            }
        }
    }

    [Fact]
    public async Task ComposeWithSelectedDaprHomeAttestsNativeRuntimeAndComposesResourcesAsync()
    {
        string pinnedHome = Path.Combine(Path.GetTempPath(), "pinned-dapr-home-" + Guid.NewGuid().ToString("N"));
        string expectedDaprd = Path.Combine(pinnedHome, ".dapr", "bin", DaprdFileName);
        using DaprHomeEnvScope envScope = new(pinnedHome);
        List<ProcessStartInfo> calls = [];

        IDistributedApplicationBuilder builder = CreateBuilder();
        PlatformCompositionOptions options = CreateOptions(active: "eventstore") with
        {
            ValidateAmbientDaprTools = true,
            AmbientDaprProbeRunner = (start, _, _) =>
            {
                calls.Add(start);
                return Task.FromResult(new CompositionProcessResult(true, 0, ExpectedRuntime + "\n", false));
            },
            AmbientDaprFileExists = path => string.Equals(path, expectedDaprd, StringComparison.Ordinal),
        };

        PlatformAppModel.Compose(builder, options);
        await using ServiceProvider services = builder.Services.BuildServiceProvider();
        _ = services.GetRequiredService<PlatformCompositionWorkspace>();

        calls.Count.ShouldBe(1);
        calls[0].FileName.ShouldBe(expectedDaprd);
        calls[0].ArgumentList.ShouldBe(["--version"]);
        IResource[] servers = builder.Resources.Where(static r => r.Annotations.OfType<PlatformServerAnnotation>().Any()).ToArray();
        servers.ShouldNotBeEmpty();
        foreach (IResource server in servers)
        {
            DaprSidecarOptions sidecar = server.Annotations.OfType<DaprSidecarAnnotation>().Single()
                .Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
            sidecar.RuntimePath.ShouldBe(pinnedHome, server.Name);
        }
    }

    [Theory]
    [InlineData("missing")]
    [InlineData("mismatch")]
    [InlineData("unparseable")]
    [InlineData("non-zero")]
    public void ComposeWithSelectedDaprHomeRefusesIncompatibleNativeRuntimeBeforeCreatingWorkspaceOrAddingResources(string mode)
    {
        string pinnedHome = Path.Combine(Path.GetTempPath(), "pinned-dapr-fail-" + Guid.NewGuid().ToString("N"));
        string expectedDaprd = Path.Combine(pinnedHome, ".dapr", "bin", DaprdFileName);
        string certParent = Path.Combine(Path.GetTempPath(), "selected-preflight-cert-" + Guid.NewGuid().ToString("N"), "certs");
        string wrongRuntime = MismatchedVersion(ExpectedRuntime, "1.19.3");
        using DaprHomeEnvScope envScope = new(pinnedHome);

        IDistributedApplicationBuilder builder = CreateBuilder();
        builder.Configuration["Dapr:Mtls:CertificateDirectory"] = certParent;
        int hostedServicesBefore = builder.Services.Count(static s => s.ServiceType == typeof(IHostedService));
        PlatformCompositionOptions options = CreateOptions(active: "tenants") with
        {
            ValidateAmbientDaprTools = true,
            AmbientDaprProbeRunner = (start, _, _) =>
            {
                start.FileName.ShouldBe(expectedDaprd);
                return Task.FromResult(mode switch
                {
                    "mismatch" => new CompositionProcessResult(true, 0, wrongRuntime + "\n", false),
                    "unparseable" => new CompositionProcessResult(true, 0, "garbled-version\n", false),
                    _ => new CompositionProcessResult(true, 2, string.Empty, false),
                });
            },
            AmbientDaprFileExists = _ => mode != "missing",
        };

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(builder, options));
        failure.Message.ShouldContain(expectedDaprd);
        failure.Message.ShouldContain(ExpectedRuntime);
        failure.Message.ShouldContain("HEXALITH_DAPR_HOME");
        if (mode == "mismatch")
        {
            failure.Message.ShouldContain(wrongRuntime);
        }
        else if (mode == "unparseable")
        {
            failure.Message.ShouldContain("garbled-version");
        }
        else if (mode == "missing")
        {
            failure.Message.ShouldContain("not found");
        }
        else
        {
            failure.Message.ShouldContain("exited with code 2");
        }

        Directory.Exists(certParent).ShouldBeFalse();
        builder.Resources.ShouldBeEmpty();
        builder.Services.Count(static s => s.ServiceType == typeof(IHostedService)).ShouldBe(hostedServicesBefore);
        builder.Services.Any(static s => s.ServiceType == typeof(PlatformCompositionWorkspace)).ShouldBeFalse();
    }

    [Fact]
    public async Task ComposeWithRunPlanDaprHomeSkipsAmbientPreflightAsync()
    {
        string runDir = Path.Combine(Path.GetTempPath(), "platform-runplan-dapr-" + Guid.NewGuid().ToString("N"));
        string pinnedHome = Path.Combine(runDir, "pinned-dapr");
        using DaprHomeEnvScope envScope = new(null);
        int probes = 0;

        try
        {
            IDistributedApplicationBuilder builder = CreateBuilder();
            PlatformCompositionOptions baseOptions = CreateOptions(active: "eventstore");
            SourceMapping mapping = baseOptions.Mapping with
            {
                Entries = [.. baseOptions.Mapping.Entries, new SourceMappingEntry("Hexalith.Platform", "source", Root)],
            };
            CompositionRunPlan plan = CompositionRunPlanFactory.Create(
                CompositionRunPlanFactory.NewRunId(),
                runDir,
                pinnedHome,
                CompositionPortAllocator.Allocate(1),
                [],
                [],
                mapping,
                [Path.Combine(Root, "references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json")],
                "eventstore",
                typeof(PlatformAppModel).Assembly.Location);
            await CompositionDaprComponentRenderer.WriteAsync(plan, TestContext.Current.CancellationToken);

            PlatformAppModel.ComposeRun(
                builder,
                plan,
                CompositionSigningKey.Create(),
                null,
                options =>
                {
                    Dictionary<string, string> configuration = new(options.Configuration, StringComparer.Ordinal)
                    {
                        ["eventstore/gateway/EventStore:OperationalStateStoreComponentPath"] = string.Empty,
                        ["eventstore/gateway/EventStore:ResiliencyConfigPath"] = string.Empty,
                    };
                    return options with
                    {
                        Configuration = configuration,
                        ValidateAmbientDaprTools = true,
                        AmbientDaprProbeRunner = (_, _, _) =>
                        {
                            probes++;
                            return Task.FromResult(new CompositionProcessResult(false, -1, string.Empty, false));
                        },
                        AmbientDaprFileExists = _ => false,
                    };
                });

            probes.ShouldBe(0);
            IResource[] servers = builder.Resources.Where(static r => r.Annotations.OfType<PlatformServerAnnotation>().Any()).ToArray();
            servers.ShouldNotBeEmpty();
            foreach (IResource server in servers)
            {
                DaprSidecarOptions sidecar = server.Annotations.OfType<DaprSidecarAnnotation>().Single()
                    .Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
                sidecar.RuntimePath.ShouldBe(pinnedHome, server.Name);
            }
        }
        finally
        {
            await CompositionWorkspace.TryDeleteAsync(runDir, CancellationToken.None);
        }
    }

    [Theory]
    [InlineData(null)]
    [InlineData("   ")]
    public async Task ComposeWithMatchingAmbientDaprSetsRuntimePathAndComposesResourcesAsync(string? configuredDaprHome)
    {
        using DaprHomeEnvScope envScope = new(configuredDaprHome);
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-dapr-ok-" + Guid.NewGuid().ToString("N"));
        string expectedDaprd = Path.Combine(ambientHome, ".dapr", "bin", DaprdFileName);
        int probes = 0;

        IDistributedApplicationBuilder builder = CreateBuilder();
        PlatformCompositionOptions options = CreateOptions(active: "eventstore") with
        {
            ValidateAmbientDaprTools = true,
            AmbientDaprHome = ambientHome,
            AmbientDaprProbeRunner = (start, _, _) =>
            {
                probes++;
                return Task.FromResult(start.FileName == "dapr"
                    ? new CompositionProcessResult(true, 0, MatchingCliOutput(), false)
                    : new CompositionProcessResult(true, 0, ExpectedRuntime, false));
            },
            AmbientDaprFileExists = path => string.Equals(path, expectedDaprd, StringComparison.Ordinal),
        };

        PlatformAppModel.Compose(builder, options);
        await using ServiceProvider services = builder.Services.BuildServiceProvider();
        _ = services.GetRequiredService<PlatformCompositionWorkspace>();

        probes.ShouldBe(2);
        IResource[] servers = builder.Resources.Where(static r => r.Annotations.OfType<PlatformServerAnnotation>().Any()).ToArray();
        servers.ShouldNotBeEmpty();
        foreach (IResource server in servers)
        {
            DaprSidecarOptions sidecar = server.Annotations.OfType<DaprSidecarAnnotation>().Single()
                .Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
            sidecar.RuntimePath.ShouldBe(ambientHome, server.Name);
        }
    }

    [Theory]
    [InlineData(null)]
    [InlineData("   ")]
    public void ComposeRefusesAmbientMismatchBeforeCreatingWorkspaceOrAddingResources(string? configuredDaprHome)
    {
        using DaprHomeEnvScope envScope = new(configuredDaprHome);
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-dapr-fail-" + Guid.NewGuid().ToString("N"));
        string certParent = Path.Combine(Path.GetTempPath(), "ambient-preflight-cert-" + Guid.NewGuid().ToString("N"), "certs");
        string wrongCli = MismatchedVersion(ExpectedCli, "1.18.2");

        IDistributedApplicationBuilder builder = CreateBuilder();
        builder.Configuration["Dapr:Mtls:CertificateDirectory"] = certParent;
        int hostedServicesBefore = builder.Services.Count(static s => s.ServiceType == typeof(IHostedService));
        PlatformCompositionOptions options = CreateOptions(active: "tenants") with
        {
            ValidateAmbientDaprTools = true,
            AmbientDaprHome = ambientHome,
            AmbientDaprProbeRunner = (_, _, _) => Task.FromResult(new CompositionProcessResult(
                true,
                0,
                $"CLI version: {wrongCli}\nRuntime version: {ExpectedRuntime}\n",
                false)),
            AmbientDaprFileExists = _ => true,
        };

        InvalidDataException failure = Should.Throw<InvalidDataException>(() => PlatformAppModel.Compose(builder, options));
        failure.Message.ShouldContain(ExpectedCli);
        failure.Message.ShouldContain(wrongCli);
        failure.Message.ShouldContain("HEXALITH_DAPR_HOME");
        Directory.Exists(certParent).ShouldBeFalse();
        builder.Resources.ShouldBeEmpty();
        builder.Services.Count(static s => s.ServiceType == typeof(IHostedService)).ShouldBe(hostedServicesBefore);
        builder.Services.Any(static s => s.ServiceType == typeof(PlatformCompositionWorkspace)).ShouldBeFalse();
    }

    [Fact]
    public async Task ComposeInPublishModeSkipsAmbientPreflightAsync()
    {
        using DaprHomeEnvScope envScope = new(null);
        int probes = 0;

        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = ["--publisher", "manifest"],
            AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
            ProjectDirectory = Root,
            DisableDashboard = true,
            AllowUnsecuredTransport = true,
        });
        builder.Environment.EnvironmentName = Environments.Development;
        builder.Configuration["Dapr:Mtls:CertificateDirectory"] = null;
        builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(Path.GetTempPath(), "test-dcp-not-started");
        builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(Path.GetTempPath(), "test-dashboard-not-started");
        builder.ExecutionContext.IsRunMode.ShouldBeFalse();

        PlatformCompositionOptions options = CreateOptions(active: "eventstore") with
        {
            ValidateAmbientDaprTools = true,
            AmbientDaprProbeRunner = (_, _, _) =>
            {
                probes++;
                return Task.FromResult(new CompositionProcessResult(false, -1, string.Empty, false));
            },
            AmbientDaprFileExists = _ => false,
        };

        PlatformAppModel.Compose(builder, options);
        await using ServiceProvider services = builder.Services.BuildServiceProvider();
        _ = services.GetRequiredService<PlatformCompositionWorkspace>();

        probes.ShouldBe(0);
        builder.Resources.ShouldNotBeEmpty();
    }

    [Fact]
    public async Task ComposeDefaultInProcessCallerSkipsAmbientPreflightAsync()
    {
        using DaprHomeEnvScope envScope = new(null);
        int probes = 0;

        IDistributedApplicationBuilder builder = CreateBuilder();
        PlatformCompositionOptions options = CreateOptions(active: "eventstore") with
        {
            AmbientDaprProbeRunner = (_, _, _) =>
            {
                probes++;
                return Task.FromResult(new CompositionProcessResult(false, -1, string.Empty, false));
            },
            AmbientDaprFileExists = _ => false,
        };

        options.ValidateAmbientDaprTools.ShouldBeFalse();
        PlatformAppModel.Compose(builder, options);
        await using ServiceProvider services = builder.Services.BuildServiceProvider();
        _ = services.GetRequiredService<PlatformCompositionWorkspace>();

        probes.ShouldBe(0);
        builder.Resources.Where(static r => r.Annotations.OfType<PlatformServerAnnotation>().Any()).ShouldNotBeEmpty();
    }

    [Fact]
    public async Task ComposeEntryDefaultMappingRefusesAmbientDriftBeforeAddingResourcesAsync()
    {
        using DaprHomeEnvScope envScope = new(null);
        string fixtureRoot = Path.Combine(Path.GetTempPath(), "platform-entry-root-" + Guid.NewGuid().ToString("N"));
        string mappingWorkspace = Path.Combine(Path.GetTempPath(), "platform-entry-map-" + Guid.NewGuid().ToString("N"));
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-entry-fail-" + Guid.NewGuid().ToString("N"));
        string certParent = Path.Combine(Path.GetTempPath(), "ambient-preflight-cert-" + Guid.NewGuid().ToString("N"), "certs");
        string wrongRuntime = MismatchedVersion(ExpectedRuntime, "1.19.3");

        try
        {
            PrepareEntryPlatformRoot(fixtureRoot);
            PlatformCompositionOptions baseOptions = CreateOptions(active: "tenants");
            await SourceMappingMaterializer.WriteAsync(baseOptions.Mapping, mappingWorkspace, TestContext.Current.CancellationToken);

            IDistributedApplicationBuilder builder = CreateBuilder(fixtureRoot);
            builder.Configuration["Dapr:Mtls:CertificateDirectory"] = certParent;
            builder.Configuration["Platform:ActiveModule"] = "tenants";
            builder.Configuration["Platform:SourceMapping:Path"] = Path.Combine(mappingWorkspace, "source-mapping", "mapping.json");
            builder.Configuration["Platform:SourceMapping:Hash"] = baseOptions.Mapping.ContentHash;
            int hostedServicesBefore = builder.Services.Count(static s => s.ServiceType == typeof(IHostedService));

            InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
                PlatformAppModel.ComposeEntry(
                    builder,
                    validateAmbientDaprTools: true,
                    ambientDaprHome: ambientHome,
                    ambientDaprProbeRunner: (_, _, _) => Task.FromResult(new CompositionProcessResult(
                        true,
                        0,
                        $"CLI version: {ExpectedCli}\nRuntime version: {wrongRuntime}\n",
                        false)),
                    ambientDaprFileExists: _ => true));

            failure.Message.ShouldContain(ExpectedRuntime);
            failure.Message.ShouldContain(wrongRuntime);
            failure.Message.ShouldContain("HEXALITH_DAPR_HOME");
            Directory.Exists(certParent).ShouldBeFalse();
            builder.Resources.ShouldBeEmpty();
            builder.Services.Count(static s => s.ServiceType == typeof(IHostedService)).ShouldBe(hostedServicesBefore);
            builder.Services.Any(static s => s.ServiceType == typeof(PlatformCompositionWorkspace)).ShouldBeFalse();
        }
        finally
        {
            await CompositionWorkspace.TryDeleteAsync(mappingWorkspace, CancellationToken.None);
            await CompositionWorkspace.TryDeleteAsync(fixtureRoot, CancellationToken.None);
        }
    }

    [Fact]
    public async Task ComposeEntryAgentsBranchPropagatesAmbientPreflightRefusalWithoutSwallowingAsync()
    {
        using DaprHomeEnvScope envScope = new(null);
        string siblingRoot = Path.Combine(Path.GetTempPath(), "agents-preflight-" + Guid.NewGuid().ToString("N"));
        string profilePath = Path.GetTempFileName();
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-agents-" + Guid.NewGuid().ToString("N"));
        string certParent = Path.Combine(Path.GetTempPath(), "ambient-preflight-cert-" + Guid.NewGuid().ToString("N"), "certs");
        string expectedDaprd = Path.Combine(ambientHome, ".dapr", "bin", DaprdFileName);
        string wrongCli = MismatchedVersion(ExpectedCli, "1.18.2");

        try
        {
            WriteDummyAgentsSiblings(siblingRoot);
            File.WriteAllText(profilePath, CompleteAgentsProfile(siblingRoot).ToJsonString());

            IDistributedApplicationBuilder refusingBuilder = CreateBuilder();
            refusingBuilder.Configuration["Dapr:Mtls:CertificateDirectory"] = certParent;
            refusingBuilder.Configuration["Platform:Agents:Enabled"] = "true";
            refusingBuilder.Configuration[AgentsHostComposition.ProfilePathKey] = profilePath;
            int hostedServicesBefore = refusingBuilder.Services.Count(static s => s.ServiceType == typeof(IHostedService));

            // Must throw InvalidDataException directly and NOT be swallowed into DependencyNotAvailable: EXT-HOST-1.
            InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
                PlatformAppModel.ComposeEntry(
                    refusingBuilder,
                    validateAmbientDaprTools: true,
                    ambientDaprHome: ambientHome,
                    ambientDaprProbeRunner: (_, _, _) => Task.FromResult(new CompositionProcessResult(
                        true,
                        0,
                        $"CLI version: {wrongCli}\nRuntime version: {ExpectedRuntime}\n",
                        false)),
                    ambientDaprFileExists: _ => true));

            failure.Message.ShouldContain(ExpectedCli);
            failure.Message.ShouldContain(wrongCli);
            failure.Message.ShouldContain("HEXALITH_DAPR_HOME");
            Directory.Exists(certParent).ShouldBeFalse();
            refusingBuilder.Resources.ShouldBeEmpty();
            refusingBuilder.Services.Count(static s => s.ServiceType == typeof(IHostedService)).ShouldBe(hostedServicesBefore);
            refusingBuilder.Services.Any(static s => s.ServiceType == typeof(PlatformCompositionWorkspace)).ShouldBeFalse();

            // Matching ambient Dapr succeeds and assigns ambientHome as RuntimePath on every sidecar.
            IDistributedApplicationBuilder matchingBuilder = CreateBuilder();
            matchingBuilder.Configuration["Platform:Agents:Enabled"] = "true";
            matchingBuilder.Configuration[AgentsHostComposition.ProfilePathKey] = profilePath;

            PlatformAppModel.ComposeEntry(
                matchingBuilder,
                validateAmbientDaprTools: true,
                ambientDaprHome: ambientHome,
                ambientDaprProbeRunner: (start, _, _) => Task.FromResult(start.FileName == "dapr"
                    ? new CompositionProcessResult(true, 0, MatchingCliOutput(), false)
                    : new CompositionProcessResult(true, 0, ExpectedRuntime, false)),
                ambientDaprFileExists: path => string.Equals(path, expectedDaprd, StringComparison.Ordinal));

            ProjectResource[] projects = matchingBuilder.Resources.OfType<ProjectResource>().ToArray();
            projects.Length.ShouldBe(7);
            string? agentsWorkspace = null;
            try
            {
                foreach (ProjectResource project in projects)
                {
                    DaprSidecarOptions sidecar = project.Annotations.OfType<DaprSidecarAnnotation>().Single()
                        .Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
                    sidecar.RuntimePath.ShouldBe(ambientHome, project.Name);
                    agentsWorkspace ??= Path.GetDirectoryName(sidecar.Config);
                }
            }
            finally
            {
                if (!string.IsNullOrWhiteSpace(agentsWorkspace))
                {
                    await CompositionWorkspace.TryDeleteAsync(agentsWorkspace, CancellationToken.None);
                }
            }
        }
        finally
        {
            if (File.Exists(profilePath))
            {
                File.Delete(profilePath);
            }

            await CompositionWorkspace.TryDeleteAsync(siblingRoot, CancellationToken.None);
        }
    }

    [Fact]
    public void ComposeEntryWorksBranchRefusesAmbientMismatchBeforeCreatingWorkspaceOrAllocatingPorts()
    {
        using DaprHomeEnvScope envScope = new(null);
        using WorksPreflightFixture fixture = new(Root);
        string ambientHome = Path.Combine(Path.GetTempPath(), "ambient-works-" + Guid.NewGuid().ToString("N"));
        string certParent = Path.Combine(Path.GetTempPath(), "ambient-preflight-cert-" + Guid.NewGuid().ToString("N"), "certs");

        IDistributedApplicationBuilder builder = fixture.Builder();
        builder.Configuration["Dapr:Mtls:CertificateDirectory"] = certParent;
        builder.Configuration["Platform:Works:Enabled"] = "true";
        int hostedServicesBefore = builder.Services.Count(static s => s.ServiceType == typeof(IHostedService));

        InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
            PlatformAppModel.ComposeEntry(
                builder,
                validateAmbientDaprTools: true,
                ambientDaprHome: ambientHome,
                ambientDaprProbeRunner: (start, _, _) => Task.FromResult(start.FileName == "dapr"
                    ? new CompositionProcessResult(true, 0, MatchingCliOutput(), false)
                    : new CompositionProcessResult(true, 0, MismatchedVersion(ExpectedRuntime, "1.19.3"), false)),
                ambientDaprFileExists: _ => true));

        failure.Message.ShouldContain(Path.Combine(ambientHome, ".dapr", "bin", DaprdFileName));
        failure.Message.ShouldContain(ExpectedRuntime);
        failure.Message.ShouldContain("HEXALITH_DAPR_HOME");
        Directory.Exists(certParent).ShouldBeFalse();
        builder.Resources.ShouldBeEmpty();
        builder.Services.Count(static s => s.ServiceType == typeof(IHostedService)).ShouldBe(hostedServicesBefore);
        builder.Services.Any(static s => s.ServiceType == typeof(PlatformCompositionWorkspace)).ShouldBeFalse();

        // When HEXALITH_DAPR_HOME is explicitly set, direct entry attests its native daprd binary before proceeding.
        string pinnedHome = Path.Combine(fixture.Root, "pinned-dapr");
        string expectedPinnedDaprd = Path.Combine(pinnedHome, ".dapr", "bin", DaprdFileName);
        string wrongPinnedRuntime = MismatchedVersion(ExpectedRuntime, "1.19.3");
        Environment.SetEnvironmentVariable("HEXALITH_DAPR_HOME", pinnedHome);

        IDistributedApplicationBuilder mismatchPinnedBuilder = fixture.Builder();
        mismatchPinnedBuilder.Configuration["Dapr:Mtls:CertificateDirectory"] = certParent;
        mismatchPinnedBuilder.Configuration["Platform:Works:Enabled"] = "true";
        InvalidDataException selectedFailure = Should.Throw<InvalidDataException>(() =>
            PlatformAppModel.ComposeEntry(
                mismatchPinnedBuilder,
                validateAmbientDaprTools: true,
                ambientDaprHome: ambientHome,
                ambientDaprProbeRunner: (start, _, _) =>
                {
                    start.FileName.ShouldBe(expectedPinnedDaprd);
                    return Task.FromResult(new CompositionProcessResult(true, 0, wrongPinnedRuntime + "\n", false));
                },
                ambientDaprFileExists: path => string.Equals(path, expectedPinnedDaprd, StringComparison.Ordinal)));
        selectedFailure.Message.ShouldContain(expectedPinnedDaprd);
        selectedFailure.Message.ShouldContain(ExpectedRuntime);
        selectedFailure.Message.ShouldContain(wrongPinnedRuntime);
        Directory.Exists(certParent).ShouldBeFalse();
        mismatchPinnedBuilder.Resources.ShouldBeEmpty();

        // When selected daprd matches the catalog, attestation succeeds (1 probe, no ambient CLI probe) and reaches DevelopmentCatalogProfile check.
        List<ProcessStartInfo> matchingProbes = [];
        IDistributedApplicationBuilder pinnedBuilder = fixture.Builder();
        pinnedBuilder.Configuration["Platform:Works:Enabled"] = "true";
        Should.Throw<InvalidOperationException>(() =>
            PlatformAppModel.ComposeEntry(
                pinnedBuilder,
                validateAmbientDaprTools: true,
                ambientDaprHome: ambientHome,
                ambientDaprProbeRunner: (start, _, _) =>
                {
                    matchingProbes.Add(start);
                    return Task.FromResult(new CompositionProcessResult(true, 0, ExpectedRuntime + "\n", false));
                },
                ambientDaprFileExists: path => string.Equals(path, expectedPinnedDaprd, StringComparison.Ordinal)))
            .Message.ShouldContain("Platform:Works:DevelopmentCatalogProfile");
        matchingProbes.Count.ShouldBe(1);
        matchingProbes[0].FileName.ShouldBe(expectedPinnedDaprd);
        pinnedBuilder.Resources.ShouldBeEmpty();
    }

    [Fact]
    public async Task ComposeEntryDefaultMappingAttestsSelectedDaprHomeAndRefusesDriftBeforeAddingResourcesAsync()
    {
        string pinnedHome = Path.Combine(Path.GetTempPath(), "selected-entry-home-" + Guid.NewGuid().ToString("N"));
        string expectedDaprd = Path.Combine(pinnedHome, ".dapr", "bin", DaprdFileName);
        using DaprHomeEnvScope envScope = new(pinnedHome);
        string fixtureRoot = Path.Combine(Path.GetTempPath(), "platform-entry-selected-root-" + Guid.NewGuid().ToString("N"));
        string mappingWorkspace = Path.Combine(Path.GetTempPath(), "platform-entry-selected-map-" + Guid.NewGuid().ToString("N"));
        string certParent = Path.Combine(Path.GetTempPath(), "selected-preflight-cert-" + Guid.NewGuid().ToString("N"), "certs");
        string wrongRuntime = MismatchedVersion(ExpectedRuntime, "1.19.3");

        try
        {
            PrepareEntryPlatformRoot(fixtureRoot);
            PlatformCompositionOptions baseOptions = CreateOptions(active: "eventstore");
            await SourceMappingMaterializer.WriteAsync(baseOptions.Mapping, mappingWorkspace, TestContext.Current.CancellationToken);

            IDistributedApplicationBuilder refusingBuilder = CreateBuilder(fixtureRoot);
            refusingBuilder.Configuration["Dapr:Mtls:CertificateDirectory"] = certParent;
            refusingBuilder.Configuration["Platform:ActiveModule"] = "eventstore";
            refusingBuilder.Configuration["Platform:SourceMapping:Path"] = Path.Combine(mappingWorkspace, "source-mapping", "mapping.json");
            refusingBuilder.Configuration["Platform:SourceMapping:Hash"] = baseOptions.Mapping.ContentHash;
            int hostedServicesBefore = refusingBuilder.Services.Count(static s => s.ServiceType == typeof(IHostedService));

            InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
                PlatformAppModel.ComposeEntry(
                    refusingBuilder,
                    validateAmbientDaprTools: true,
                    ambientDaprHome: null,
                    ambientDaprProbeRunner: (start, _, _) =>
                    {
                        start.FileName.ShouldBe(expectedDaprd);
                        return Task.FromResult(new CompositionProcessResult(true, 0, wrongRuntime + "\n", false));
                    },
                    ambientDaprFileExists: path => string.Equals(path, expectedDaprd, StringComparison.Ordinal)));

            failure.Message.ShouldContain(expectedDaprd);
            failure.Message.ShouldContain(ExpectedRuntime);
            failure.Message.ShouldContain(wrongRuntime);
            Directory.Exists(certParent).ShouldBeFalse();
            refusingBuilder.Resources.ShouldBeEmpty();
            refusingBuilder.Services.Count(static s => s.ServiceType == typeof(IHostedService)).ShouldBe(hostedServicesBefore);
            refusingBuilder.Services.Any(static s => s.ServiceType == typeof(PlatformCompositionWorkspace)).ShouldBeFalse();

            List<ProcessStartInfo> matchingProbes = [];
            IDistributedApplicationBuilder matchingBuilder = CreateBuilder(fixtureRoot);
            matchingBuilder.Configuration["Platform:ActiveModule"] = "eventstore";
            matchingBuilder.Configuration["Platform:SourceMapping:Path"] = Path.Combine(mappingWorkspace, "source-mapping", "mapping.json");
            matchingBuilder.Configuration["Platform:SourceMapping:Hash"] = baseOptions.Mapping.ContentHash;

            PlatformAppModel.ComposeEntry(
                matchingBuilder,
                validateAmbientDaprTools: true,
                ambientDaprHome: null,
                ambientDaprProbeRunner: (start, _, _) =>
                {
                    matchingProbes.Add(start);
                    return Task.FromResult(new CompositionProcessResult(true, 0, ExpectedRuntime + "\n", false));
                },
                ambientDaprFileExists: path => string.Equals(path, expectedDaprd, StringComparison.Ordinal));
            await using ServiceProvider services = matchingBuilder.Services.BuildServiceProvider();
            _ = services.GetRequiredService<PlatformCompositionWorkspace>();

            matchingProbes.Count.ShouldBe(1);
            matchingProbes[0].FileName.ShouldBe(expectedDaprd);
            IResource[] servers = matchingBuilder.Resources.Where(static r => r.Annotations.OfType<PlatformServerAnnotation>().Any()).ToArray();
            servers.ShouldNotBeEmpty();
            foreach (IResource server in servers)
            {
                DaprSidecarOptions sidecar = server.Annotations.OfType<DaprSidecarAnnotation>().Single()
                    .Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
                sidecar.RuntimePath.ShouldBe(pinnedHome, server.Name);
            }
        }
        finally
        {
            await CompositionWorkspace.TryDeleteAsync(mappingWorkspace, CancellationToken.None);
            await CompositionWorkspace.TryDeleteAsync(fixtureRoot, CancellationToken.None);
        }
    }

    [Fact]
    public async Task ComposeEntryAgentsBranchAttestsSelectedDaprHomeAndPropagatesRefusalWithoutSwallowingAsync()
    {
        string pinnedHome = Path.Combine(Path.GetTempPath(), "selected-agents-home-" + Guid.NewGuid().ToString("N"));
        string expectedDaprd = Path.Combine(pinnedHome, ".dapr", "bin", DaprdFileName);
        using DaprHomeEnvScope envScope = new(pinnedHome);
        string siblingRoot = Path.Combine(Path.GetTempPath(), "agents-selected-preflight-" + Guid.NewGuid().ToString("N"));
        string profilePath = Path.GetTempFileName();
        string certParent = Path.Combine(Path.GetTempPath(), "selected-preflight-cert-" + Guid.NewGuid().ToString("N"), "certs");
        string wrongRuntime = MismatchedVersion(ExpectedRuntime, "1.19.3");

        try
        {
            WriteDummyAgentsSiblings(siblingRoot);
            File.WriteAllText(profilePath, CompleteAgentsProfile(siblingRoot).ToJsonString());

            IDistributedApplicationBuilder refusingBuilder = CreateBuilder();
            refusingBuilder.Configuration["Dapr:Mtls:CertificateDirectory"] = certParent;
            refusingBuilder.Configuration["Platform:Agents:Enabled"] = "true";
            refusingBuilder.Configuration[AgentsHostComposition.ProfilePathKey] = profilePath;
            int hostedServicesBefore = refusingBuilder.Services.Count(static s => s.ServiceType == typeof(IHostedService));

            InvalidDataException failure = Should.Throw<InvalidDataException>(() =>
                PlatformAppModel.ComposeEntry(
                    refusingBuilder,
                    validateAmbientDaprTools: true,
                    ambientDaprHome: null,
                    ambientDaprProbeRunner: (start, _, _) =>
                    {
                        start.FileName.ShouldBe(expectedDaprd);
                        return Task.FromResult(new CompositionProcessResult(true, 0, wrongRuntime + "\n", false));
                    },
                    ambientDaprFileExists: path => string.Equals(path, expectedDaprd, StringComparison.Ordinal)));

            failure.Message.ShouldContain(expectedDaprd);
            failure.Message.ShouldContain(ExpectedRuntime);
            failure.Message.ShouldContain(wrongRuntime);
            Directory.Exists(certParent).ShouldBeFalse();
            refusingBuilder.Resources.ShouldBeEmpty();
            refusingBuilder.Services.Count(static s => s.ServiceType == typeof(IHostedService)).ShouldBe(hostedServicesBefore);
            refusingBuilder.Services.Any(static s => s.ServiceType == typeof(PlatformCompositionWorkspace)).ShouldBeFalse();

            List<ProcessStartInfo> matchingProbes = [];
            IDistributedApplicationBuilder matchingBuilder = CreateBuilder();
            matchingBuilder.Configuration["Platform:Agents:Enabled"] = "true";
            matchingBuilder.Configuration[AgentsHostComposition.ProfilePathKey] = profilePath;

            PlatformAppModel.ComposeEntry(
                matchingBuilder,
                validateAmbientDaprTools: true,
                ambientDaprHome: null,
                ambientDaprProbeRunner: (start, _, _) =>
                {
                    matchingProbes.Add(start);
                    return Task.FromResult(new CompositionProcessResult(true, 0, ExpectedRuntime + "\n", false));
                },
                ambientDaprFileExists: path => string.Equals(path, expectedDaprd, StringComparison.Ordinal));

            matchingProbes.Count.ShouldBe(1);
            matchingProbes[0].FileName.ShouldBe(expectedDaprd);
            ProjectResource[] projects = matchingBuilder.Resources.OfType<ProjectResource>().ToArray();
            projects.Length.ShouldBe(7);
            string? agentsWorkspace = null;
            try
            {
                foreach (ProjectResource project in projects)
                {
                    DaprSidecarOptions sidecar = project.Annotations.OfType<DaprSidecarAnnotation>().Single()
                        .Sidecar.Annotations.OfType<DaprSidecarOptionsAnnotation>().Single().Options;
                    sidecar.RuntimePath.ShouldBe(pinnedHome, project.Name);
                    agentsWorkspace ??= Path.GetDirectoryName(sidecar.Config);
                }
            }
            finally
            {
                if (!string.IsNullOrWhiteSpace(agentsWorkspace))
                {
                    await CompositionWorkspace.TryDeleteAsync(agentsWorkspace, CancellationToken.None);
                }
            }
        }
        finally
        {
            if (File.Exists(profilePath))
            {
                File.Delete(profilePath);
            }

            await CompositionWorkspace.TryDeleteAsync(siblingRoot, CancellationToken.None);
        }
    }

    [Fact]
    public void FileAppHostEnablesAmbientDaprPreflight()
    {
        string appHost = File.ReadAllText(Path.Combine(Root, "apphost.cs"));
        appHost.ShouldContain("PlatformAppModel.ComposeEntry(builder, validateAmbientDaprTools: true);");
    }

    private static IDistributedApplicationBuilder CreateBuilder(string? projectDirectory = null)
    {
        IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
        {
            Args = [],
            AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
            ProjectDirectory = projectDirectory ?? Root,
            DisableDashboard = true,
            AllowUnsecuredTransport = true,
        });
        builder.Environment.EnvironmentName = Environments.Development;
        builder.Configuration["Dapr:Mtls:CertificateDirectory"] = null;
        builder.Configuration["DcpPublisher:CliPath"] = Path.Combine(Path.GetTempPath(), "test-dcp-not-started");
        builder.Configuration["DcpPublisher:DashboardPath"] = Path.Combine(Path.GetTempPath(), "test-dashboard-not-started");
        return builder;
    }

    private static PlatformCompositionOptions CreateOptions(string? active = null)
    {
        SourceMappingEntry[] entries = Directory.GetDirectories(Path.Combine(Root, "references"), "Hexalith.*")
            .Where(static path => Path.GetFileName(path) != "Hexalith.Parties")
            .Select(path => new SourceMappingEntry(Path.GetFileName(path), "source", PlatformTestRepository.ReferenceRoot(Root, Path.GetFileName(path))))
            .ToArray();
        return new PlatformCompositionOptions
        {
            PlatformRoot = Root,
            Mapping = new SourceMapping(WorkspaceMode.Source, Root, "Hexalith.Platform", entries, true),
            ActiveModule = active,
            Configuration = new Dictionary<string, string>(StringComparer.Ordinal)
            {
                ["eventstore/gateway/EventStore:OperationalStateStoreComponentPath"] = string.Empty,
                ["eventstore/gateway/EventStore:ResiliencyConfigPath"] = string.Empty,
            },
            EventStoreSeedProject = Path.Combine(
                PlatformTestRepository.ReferenceRoot(Root, "Hexalith.Builds"),
                "src",
                "hosts",
                "Hexalith.Builds.Module.EventStoreHost",
                "Hexalith.Builds.Module.EventStoreHost.csproj"),
        };
    }

    private static void PrepareEntryPlatformRoot(string fixtureRoot)
    {
        string declarationsDir = Path.Combine(fixtureRoot, "src", "Hexalith.Platform.Composition", "Declarations");
        Directory.CreateDirectory(declarationsDir);
        JsonObject profile = JsonNode.Parse(File.ReadAllText(Path.Combine(Root, "src", "Hexalith.Platform.Composition", "Declarations", "local-profile.json")))!.AsObject();
        profile["eventstore/gateway/EventStore:OperationalStateStoreComponentPath"] = string.Empty;
        profile["eventstore/gateway/EventStore:ResiliencyConfigPath"] = string.Empty;
        File.WriteAllText(Path.Combine(declarationsDir, "local-profile.json"), profile.ToJsonString());

        string refComponents = Path.Combine(fixtureRoot, "DaprComponents", "reference");
        Directory.CreateDirectory(refComponents);
        foreach (string file in Directory.GetFiles(Path.Combine(Root, "DaprComponents", "reference")))
        {
            File.Copy(file, Path.Combine(refComponents, Path.GetFileName(file)));
        }
    }

    private static JsonObject CompleteAgentsProfile(string root) => new()
    {
        ["host"] = "192.168.1.30",
        ["integrationDate"] = "2026-10-08",
        ["partiesBranch"] = "B",
        ["timing"] = new JsonObject { ["L"] = 300, ["S"] = 30, ["O"] = 600, ["H"] = 86400, ["R"] = 604800 },
        ["services"] = new JsonObject
        {
            ["eventStore"] = root,
            ["tenants"] = root,
            ["parties"] = root,
            ["conversations"] = root,
            ["agents"] = root,
        },
        ["currentTenant"] = "ref:current-tenant",
        ["globalAdministrator"] = "ref:global-administrator",
        ["humanIdentity"] = "ref:human-identity",
        ["approverEvidence"] = "ref:approver-evidence",
        ["replay"] = "ref:replay",
        ["recorder"] = "ref:recorder",
        ["worker"] = "ref:worker",
        ["spoolBackend"] = "ref:spool-backend",
        ["replicaCount"] = 3,
        ["failureModel"] = "ref:failure-model",
        ["protectionEngine"] = "ref:protection-engine",
        ["protectionObserver"] = "ref:protection-observer",
        ["partiesBinding"] = "ref:parties-binding",
        ["conversationsBinding"] = "ref:conversations-binding",
    };

    private static void WriteDummyAgentsSiblings(string root)
    {
        foreach ((string dir, string name) in new (string, string)[]
        {
            ("src/Hexalith.EventStore", "Hexalith.EventStore.csproj"),
            ("src/Hexalith.Tenants", "Hexalith.Tenants.csproj"),
            ("src/Hexalith.Tenants.Api", "Hexalith.Tenants.Api.csproj"),
            ("src/Hexalith.Parties", "Hexalith.Parties.csproj"),
            ("src/Hexalith.Conversations.Server", "Hexalith.Conversations.Server.csproj"),
            ("src/Hexalith.Agents.Server", "Hexalith.Agents.Server.csproj"),
            ("src/Hexalith.Agents.UI", "Hexalith.Agents.UI.csproj"),
        })
        {
            string folder = Path.Combine(root, dir);
            Directory.CreateDirectory(folder);
            File.WriteAllText(Path.Combine(folder, name), "<Project Sdk=\"Microsoft.NET.Sdk.Web\" />");
        }
    }

    private sealed class DaprHomeEnvScope : IDisposable
    {
        private readonly string? _previous = Environment.GetEnvironmentVariable("HEXALITH_DAPR_HOME");

        internal DaprHomeEnvScope(string? value)
            => Environment.SetEnvironmentVariable("HEXALITH_DAPR_HOME", value);

        public void Dispose()
            => Environment.SetEnvironmentVariable("HEXALITH_DAPR_HOME", _previous);
    }

    private sealed class WorksPreflightFixture : IDisposable
    {
        internal string Root { get; } = Path.Combine(Path.GetTempPath(), "works-preflight-test-" + Guid.NewGuid().ToString("N"));
        private string PlatformRoot => Path.Combine(Root, "platform");
        private string WorksRoot => Path.Combine(Root, "works");
        private string EventStoreRoot => Path.Combine(Root, "eventstore");
        private string AppHostDirectory => Path.Combine(PlatformRoot, "nested-apphost");

        internal WorksPreflightFixture(string sourceRoot)
        {
            Directory.CreateDirectory(AppHostDirectory);
            File.WriteAllText(Path.Combine(PlatformRoot, "apphost.cs"), "// fixture");
            File.WriteAllText(Path.Combine(PlatformRoot, "aspire.config.json"), "{}");
            foreach (string project in new[]
            {
                Path.Combine(WorksRoot, "src/Hexalith.Works/Hexalith.Works.csproj"),
                Path.Combine(EventStoreRoot, "src/Hexalith.EventStore/Hexalith.EventStore.csproj"),
                Path.Combine(EventStoreRoot, "src/Hexalith.EventStore.Admin.Server.Host/Hexalith.EventStore.Admin.Server.Host.csproj"),
                Path.Combine(EventStoreRoot, "src/Hexalith.EventStore.Operations/Hexalith.EventStore.Operations.csproj"),
            })
            {
                Directory.CreateDirectory(Path.GetDirectoryName(project)!);
                File.WriteAllText(project, "<Project Sdk=\"Microsoft.NET.Sdk.Web\"><PropertyGroup><TargetFramework>net11.0</TargetFramework></PropertyGroup></Project>");
            }

            foreach (string relative in new[]
            {
                "accesscontrol.yaml",
                "accesscontrol.works.yaml",
                "accesscontrol.eventstore-admin.yaml",
                "accesscontrol.eventstore-operations.yaml",
                "resiliency/resiliency.yaml",
                "statestore.yaml",
                "pubsub.yaml",
                "configstore.yaml",
                "sentry.yaml",
                "works/subscription.work.events.yaml",
                "works/subscription.work-tree.events.yaml",
            })
            {
                string target = Path.Combine(AppHostDirectory, "DaprComponents", relative);
                Directory.CreateDirectory(Path.GetDirectoryName(target)!);
                File.Copy(Path.Combine(sourceRoot, "DaprComponents", relative), target);
            }
        }

        internal IDistributedApplicationBuilder Builder()
        {
            IDistributedApplicationBuilder builder = DistributedApplication.CreateBuilder(new DistributedApplicationOptions
            {
                Args = [],
                AssemblyName = typeof(PlatformAppModel).Assembly.GetName().Name,
                ProjectDirectory = AppHostDirectory,
                DisableDashboard = true,
                AllowUnsecuredTransport = true,
            });
            builder.Environment.EnvironmentName = Environments.Development;
            builder.Configuration["Platform:Works:SourceRoot"] = WorksRoot;
            builder.Configuration["Platform:Works:EventStoreSourceRoot"] = EventStoreRoot;
            builder.Configuration["Dapr:Mtls:CertificateDirectory"] = null;
            return builder;
        }

        public void Dispose()
        {
            if (Directory.Exists(Root))
            {
                Directory.Delete(Root, recursive: true);
            }
        }
    }
}
