using Hexalith.EventStore.Testing.Fakes;
using Shouldly;

namespace Hexalith.Platform.Custody.Tests;

/// <summary>Completion of the selected state-manager save as observed by the caller.</summary>
public sealed class ActorPendingFixtureTests
{
    /// <summary>Only the selected save supplies the completion task, including its failure or cancellation.</summary>
    [Theory]
    [InlineData(1, "success")]
    [InlineData(1, "fault")]
    [InlineData(1, "cancel")]
    [InlineData(4, "success")]
    [InlineData(4, "fault")]
    [InlineData(4, "cancel")]
    public async Task FinishedIsSelectedSave(int saveNumber, string outcome)
    {
        var token = TestContext.Current.CancellationToken;
        var timeout = TimeSpan.FromSeconds(2);
        var failure = new IOException("Controlled save failure.");
        var canceled = new CancellationToken(canceled: true);
        var backend = new InMemoryStateManager();
        bool committedBeforeAfterSave = false;
        var io = ActorPendingFixture.Suspended<int>(backend, saveNumber, () =>
        {
            committedBeforeAfterSave = backend.CommittedState.TryGetValue("selected-save", out object? value)
                && Equals(value, saveNumber);
            return outcome switch
            {
                "success" => Task.CompletedTask,
                "fault" => Task.FromException(failure),
                "cancel" => Task.FromCanceled(canceled),
                _ => throw new ArgumentOutOfRangeException(nameof(outcome)),
            };
        });

        for (int i = 1; i < saveNumber; i++)
        {
            await io.Manager.SetStateAsync("selected-save", i, token).WaitAsync(timeout, token);
            await io.Manager.SaveStateAsync(token).WaitAsync(timeout, token);
        }
        io.Entered.IsCompleted.ShouldBeFalse();
        io.Finished.IsCompleted.ShouldBeFalse();

        await io.Manager.SetStateAsync("selected-save", saveNumber, token).WaitAsync(timeout, token);
        Task save = io.Manager.SaveStateAsync(token);
        try
        {
            await io.Entered.WaitAsync(timeout, token);
            io.Release.Task.IsCompleted.ShouldBeFalse();
            save.IsCompleted.ShouldBeFalse();
            io.Finished.ShouldBeSameAs(save);
            backend.CommittedState.TryGetValue("selected-save", out object? beforeRelease).ShouldBe(saveNumber > 1);
            if (saveNumber > 1) { beforeRelease.ShouldBe(saveNumber - 1); }
        }
        finally { io.Release.TrySetResult(); }

        if (outcome == "fault")
        {
            var error = await Should.ThrowAsync<IOException>(() => io.Finished.WaitAsync(timeout, token));
            error.ShouldBeSameAs(failure);
            save.IsFaulted.ShouldBeTrue();
        }
        else if (outcome == "cancel")
        {
            var error = await Should.ThrowAsync<OperationCanceledException>(() => io.Finished.WaitAsync(timeout, token));
            error.CancellationToken.ShouldBe(canceled);
            save.IsCanceled.ShouldBeTrue();
        }
        else
        {
            await io.Finished.WaitAsync(timeout, token);
            save.IsCompletedSuccessfully.ShouldBeTrue();
        }
        committedBeforeAfterSave.ShouldBeTrue();
    }
}
