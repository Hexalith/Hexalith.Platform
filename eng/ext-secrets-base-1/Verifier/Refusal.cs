namespace SecretsVerifier;

/// <summary>Only source-defined refusal codes may cross the command boundary.</summary>
internal sealed class Refusal(string code) : Exception(code);
