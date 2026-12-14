namespace Hexalith.Platform.Composition;

using System.Diagnostics;
using System.Globalization;
using Hexalith.Builds.Tooling.Runtime;

/// <summary>
/// Validates Dapr tooling against the Builds version catalog for direct file AppHost runs:
/// attests the selected native <c>daprd</c> runtime when <c>HEXALITH_DAPR_HOME</c> is configured,
/// and validates ambient global Dapr CLI and native runtime binaries when no explicit Dapr home is set.
/// </summary>
internal static class PlatformAmbientDaprPreflight
{
    internal const string ExceptionMarker = "Hexalith.Platform.Composition.AmbientDaprPreflightRefusal";

    internal static readonly TimeSpan ProbeTimeout = TimeSpan.FromSeconds(20);

    internal static string NativeRuntimePath(string daprHome)
        => Path.Combine(
            daprHome,
            ".dapr",
            "bin",
            OperatingSystem.IsWindows() ? "daprd.exe" : "daprd");

    internal static string? ResolveSelectedDaprHome(string? runPlanDaprHome = null)
    {
        if (!string.IsNullOrWhiteSpace(runPlanDaprHome))
        {
            return runPlanDaprHome;
        }

        string? configured = Environment.GetEnvironmentVariable(CompositionPrerequisiteProbe.DaprHomeVariable);
        return string.IsNullOrWhiteSpace(configured) ? null : configured;
    }

    internal static void ValidateIfAmbient(
        bool validateAmbientDaprTools,
        bool isRunMode,
        string? selectedDaprHome,
        string? ambientDaprHome = null,
        Func<ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>>? probeRunner = null,
        Func<string, bool>? fileExists = null,
        bool isRunnerOwned = false)
    {
        if (!validateAmbientDaprTools || !isRunMode || isRunnerOwned)
        {
            return;
        }

        string expectedCli = CompositionToolchainPins.DaprCliVersion;
        string expectedRuntime = CompositionToolchainPins.DaprRuntimeVersion;
        Func<ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>> runner = probeRunner ?? CompositionProcess.RunAsync;
        Func<string, bool> exists = fileExists ?? File.Exists;

        if (!string.IsNullOrWhiteSpace(selectedDaprHome))
        {
            ValidateNativeRuntime(
                selectedDaprHome,
                scopeLabel: "Selected",
                expectedCli,
                expectedRuntime,
                runner,
                exists);
            return;
        }

        string resolvedAmbientHome = ambientDaprHome ?? Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        if (string.IsNullOrWhiteSpace(resolvedAmbientHome))
        {
            throw Refusal(
                $"Ambient Dapr home could not be resolved from the user profile. Expected catalog Dapr CLI '{expectedCli}' and runtime '{expectedRuntime}'. "
                + Recommendation(expectedCli, expectedRuntime));
        }

        Dictionary<string, string> cliEnvironment = new(StringComparer.Ordinal)
        {
            [CompositionEnvironment.DaprRuntimePath] = resolvedAmbientHome,
        };
        ProcessStartInfo cliStart = CompositionProcess.CreateStartInfo(
            "dapr",
            ["--version"],
            workingDirectory: null,
            environment: cliEnvironment);
        CompositionProcessResult cliResult = runner(cliStart, ProbeTimeout, CancellationToken.None).GetAwaiter().GetResult();
        if (!cliResult.Started || cliResult.TimedOut || cliResult.ExitCode != 0)
        {
            throw Refusal(
                $"Ambient Dapr CLI probe 'dapr --version' {FormatProcessFailure(cliResult)} with {CompositionEnvironment.DaprRuntimePath}='{resolvedAmbientHome}'. "
                + $"Expected catalog Dapr CLI '{expectedCli}' and runtime '{expectedRuntime}'. "
                + Recommendation(expectedCli, expectedRuntime));
        }

        (string? observedCli, string? observedRuntime) = CompositionPrerequisiteProbe.ParseDaprVersions(cliResult.Output);
        if (!string.Equals(observedCli, expectedCli, StringComparison.Ordinal))
        {
            string displayCli = observedCli ?? "<missing>";
            throw Refusal(
                $"Ambient Dapr CLI version mismatch: expected CLI version '{expectedCli}' (catalog runtime '{expectedRuntime}'), observed '{displayCli}' "
                + $"from 'dapr --version' with {CompositionEnvironment.DaprRuntimePath}='{resolvedAmbientHome}'. "
                + Recommendation(expectedCli, expectedRuntime));
        }

        if (!string.Equals(observedRuntime, expectedRuntime, StringComparison.Ordinal))
        {
            string displayRuntime = FormatObservedRuntime(observedRuntime, cliResult.Output);
            throw Refusal(
                $"Ambient Dapr runtime version mismatch: expected runtime version '{expectedRuntime}' (catalog CLI '{expectedCli}'), observed '{displayRuntime}' "
                + $"from 'dapr --version' with {CompositionEnvironment.DaprRuntimePath}='{resolvedAmbientHome}'. "
                + Recommendation(expectedCli, expectedRuntime));
        }

        ValidateNativeRuntime(
            resolvedAmbientHome,
            scopeLabel: "Ambient",
            expectedCli,
            expectedRuntime,
            runner,
            exists);
    }

    private static void ValidateNativeRuntime(
        string daprHome,
        string scopeLabel,
        string expectedCli,
        string expectedRuntime,
        Func<ProcessStartInfo, TimeSpan, CancellationToken, Task<CompositionProcessResult>> runner,
        Func<string, bool> exists)
    {
        string daprdPath = NativeRuntimePath(daprHome);
        if (!exists(daprdPath))
        {
            throw Refusal(
                $"{scopeLabel} Dapr native runtime binary was not found at '{daprdPath}': expected runtime version '{expectedRuntime}', observed missing. "
                + Recommendation(expectedCli, expectedRuntime));
        }

        ProcessStartInfo daprdStart = CompositionProcess.CreateStartInfo(
            daprdPath,
            ["--version"],
            workingDirectory: null,
            environment: null);
        CompositionProcessResult daprdResult = runner(daprdStart, ProbeTimeout, CancellationToken.None).GetAwaiter().GetResult();
        if (!daprdResult.Started || daprdResult.TimedOut || daprdResult.ExitCode != 0)
        {
            throw Refusal(
                $"{scopeLabel} Dapr native runtime probe '{daprdPath} --version' {FormatProcessFailure(daprdResult)}. "
                + $"Expected catalog runtime version '{expectedRuntime}'. "
                + Recommendation(expectedCli, expectedRuntime));
        }

        string observedDaprd = daprdResult.Output.Trim();
        if (!string.Equals(observedDaprd, expectedRuntime, StringComparison.Ordinal))
        {
            string displayDaprd = string.IsNullOrWhiteSpace(observedDaprd) ? "<empty>" : Truncate(observedDaprd);
            throw Refusal(
                $"{scopeLabel} Dapr native runtime version mismatch at '{daprdPath}': expected runtime version '{expectedRuntime}', observed '{displayDaprd}'. "
                + Recommendation(expectedCli, expectedRuntime));
        }
    }

    private static InvalidDataException Refusal(string message)
    {
        InvalidDataException exception = new(message);
        exception.Data[ExceptionMarker] = true;
        return exception;
    }

    private static string Recommendation(string expectedCli, string expectedRuntime)
        => $"Set {CompositionPrerequisiteProbe.DaprHomeVariable} to a catalog-pinned Dapr home or install Dapr CLI {expectedCli} and runtime {expectedRuntime}.";

    private static string FormatProcessFailure(CompositionProcessResult result)
    {
        if (!result.Started)
        {
            string nativeDetail = result.StartFailure?.NativeErrorCode is int code
                ? $", native error {code.ToString(CultureInfo.InvariantCulture)}"
                : string.Empty;
            string startDetail = result.StartFailure is { } failure
                ? $" ({failure.Kind}{nativeDetail})"
                : string.Empty;
            return $"failed to start or was missing{startDetail}";
        }

        if (result.TimedOut)
        {
            return $"timed out after {ProbeTimeout.TotalSeconds.ToString(CultureInfo.InvariantCulture)}s";
        }

        return $"exited with code {result.ExitCode.ToString(CultureInfo.InvariantCulture)}";
    }

    private static string FormatObservedRuntime(string? parsedRuntime, string output)
    {
        foreach (string line in output.Split(['\r', '\n'], StringSplitOptions.RemoveEmptyEntries))
        {
            int index = line.IndexOf("Runtime version:", StringComparison.Ordinal);
            if (index >= 0)
            {
                string raw = line[(index + "Runtime version:".Length)..].Trim();
                if (raw.Length > 0)
                {
                    return Truncate(raw);
                }
            }
        }

        return parsedRuntime ?? "<missing>";
    }

    private static string Truncate(string value)
        => value.Length > 256 ? value[..256] : value;
}
