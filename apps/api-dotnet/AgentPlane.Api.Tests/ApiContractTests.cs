using System.Net;
using System.Net.Http.Json;
using Microsoft.AspNetCore.Mvc.Testing;
using Xunit;

namespace AgentPlane.Api.Tests;

public sealed class ApiContractTests : IClassFixture<WebApplicationFactory<Program>>
{
    private readonly HttpClient _client;

    public ApiContractTests(WebApplicationFactory<Program> factory)
    {
        _client = factory.CreateClient();
    }

    [Fact]
    public async Task HealthEndpointReturnsOk()
    {
        var response = await _client.GetAsync("/health");
        Assert.Equal(HttpStatusCode.OK, response.StatusCode);
    }

    [Fact]
    public async Task AgentLifecycleRegistersDeploysExecutesAndReadsTrace()
    {
        var registered = await _client.PostAsJsonAsync(
            "/agents/register",
            new { name = "support_bot", version = "1.0.0", model = "mock-gpt", owner = "platform" }
        );
        registered.EnsureSuccessStatusCode();
        var agent = await registered.Content.ReadFromJsonAsync<AgentResponse>();
        Assert.NotNull(agent);

        var deployed = await _client.PostAsJsonAsync("/agents/deploy", new { agentId = agent!.Id });
        deployed.EnsureSuccessStatusCode();

        var executed = await _client.PostAsJsonAsync(
            $"/agents/{agent.Id}/execute",
            new { inputText = "Summarize incident", userRole = "developer", toolCalls = Array.Empty<object>() }
        );
        executed.EnsureSuccessStatusCode();
        var run = await executed.Content.ReadFromJsonAsync<RunResponse>();
        Assert.NotNull(run);

        var trace = await _client.GetAsync($"/traces/{run!.RunId}");
        Assert.Equal(HttpStatusCode.OK, trace.StatusCode);
    }

    [Fact]
    public async Task ToolValidationEnforcesRbac()
    {
        var registered = await _client.PostAsJsonAsync(
            "/tools/register",
            new { name = "query_customer_data", riskLevel = "high", authType = "service", allowedRoles = new[] { "admin" } }
        );
        registered.EnsureSuccessStatusCode();

        var denied = await _client.PostAsJsonAsync(
            "/tools/validate",
            new { userRole = "developer", toolName = "query_customer_data", requestedArgs = new { customerId = "1" } }
        );
        denied.EnsureSuccessStatusCode();
        var decision = await denied.Content.ReadFromJsonAsync<ToolDecision>();
        Assert.NotNull(decision);
        Assert.False(decision!.Allowed);
    }

    private sealed record AgentResponse(int Id, string Name, string Version, string Model, string Status, string Owner);
    private sealed record RunResponse(string RunId, int AgentId, string OutputText, string Status, int LatencyMs);
    private sealed record ToolDecision(string ToolName, bool Allowed, string PolicyReason);
}
