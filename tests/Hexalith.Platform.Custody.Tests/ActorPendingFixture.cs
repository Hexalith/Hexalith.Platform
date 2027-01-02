using Dapr.Actors.Runtime;
using Hexalith.EventStore.Contracts.Security;
using Hexalith.EventStore.Testing.Fakes;
using NSubstitute;

namespace Hexalith.Platform.Custody.Tests;

/// <summary>One controlled original stage or main-save failure with actual serialized DAPR state-manager plumbing.</summary>
internal static class ActorPendingFixture
{
    internal static IActorStateManager Faulting<T>(InMemoryStateManager backend, int failSave, bool committed)
    {
        var manager = Substitute.For<IActorStateManager>(); int saves = 0;
        manager.ClearCacheAsync(Arg.Any<CancellationToken>()).Returns(call => backend.ClearCacheAsync(call.Arg<CancellationToken>()));
        manager.TryGetStateAsync<T>(Arg.Any<string>(), Arg.Any<CancellationToken>()).Returns(call => backend.TryGetStateAsync<T>(call.Arg<string>(), call.Arg<CancellationToken>()));
        manager.SetStateAsync(Arg.Any<string>(), Arg.Any<T>(), Arg.Any<CancellationToken>()).Returns(call => backend.SetStateAsync(call.Arg<string>(), call.Arg<T>(), call.Arg<CancellationToken>()));
        manager.TryGetStateAsync<AnchoredStateTransition>(Arg.Any<string>(), Arg.Any<CancellationToken>()).Returns(call => backend.TryGetStateAsync<AnchoredStateTransition>(call.Arg<string>(), call.Arg<CancellationToken>()));
        manager.SetStateAsync(Arg.Any<string>(), Arg.Any<AnchoredStateTransition>(), Arg.Any<CancellationToken>()).Returns(call => backend.SetStateAsync(call.Arg<string>(), call.Arg<AnchoredStateTransition>(), call.Arg<CancellationToken>()));
        manager.TryRemoveStateAsync(Arg.Any<string>(), Arg.Any<CancellationToken>()).Returns(call => backend.TryRemoveStateAsync(call.Arg<string>(), call.Arg<CancellationToken>()));
        manager.SaveStateAsync(Arg.Any<CancellationToken>()).Returns(async call =>
        {
            saves++; if (saves != failSave || committed) { await backend.SaveStateAsync(call.Arg<CancellationToken>()); }
            if (saves == failSave) { throw new HttpRequestException("Controlled exact pending/main save failure."); }
        }); return manager;
    }

    internal static (IActorStateManager Manager, Task Entered, TaskCompletionSource Release, Task Finished) Suspended<T>(
        InMemoryStateManager backend, int saveNumber, Func<Task>? afterSave = null)
    {
        var manager = Faulting<T>(backend, -1, false);
        int saves = 0;
        var entered = new TaskCompletionSource<CancellationToken>(TaskCreationOptions.RunContinuationsAsynchronously);
        var release = new TaskCompletionSource(TaskCreationOptions.RunContinuationsAsynchronously);

        // Give the actor and the test the same task. A signal inside the callback can precede its return.
        Task finished = SaveSelectedAsync();
        manager.SaveStateAsync(Arg.Any<CancellationToken>()).Returns(call =>
        {
            var token = call.Arg<CancellationToken>();
            if (++saves != saveNumber) { return backend.SaveStateAsync(token); }

            entered.SetResult(token);
            return finished;
        });
        return (manager, entered.Task, release, finished);

        async Task SaveSelectedAsync()
        {
            CancellationToken token = await entered.Task;
            await release.Task;
            await backend.SaveStateAsync(token);
            if (afterSave is not null) { await afterSave(); }
        }
    }
}
