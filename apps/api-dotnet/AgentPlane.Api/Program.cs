using System.Collections.Concurrent;

var builder = WebApplication.CreateBuilder(args);
var app = builder.Build();

var agents = new ConcurrentDictionary<int, AgentRecord>();
var tools = new ConcurrentDictionary<string, ToolRecord>();
var traces = new ConcurrentDictionary<string, TraceRecord>();
var evals = new ConcurrentBag<EvalRecord>();
var nextAgentId = 0;

app.MapPost("/agents/register", (AgentCreate payload) =>
{
    var id = Interlocked.Increment(ref nextAgentId);
    var agent = new AgentRecord(id, payload.Name, payload.Version, payload.Model, "registered", payload.Owner);
    agents[id] = agent;
    return Results.Ok(agent);
});

app.MapPost("/agents/deploy", (AgentDeploy payload) =>
{
    if (!agents.TryGetValue(payload.AgentId, out var agent))
    {
        return Results.NotFound();
    }

    var deployed = agent with { Status = "deployed" };
    agents[payload.AgentId] = deployed;
    return Results.Ok(deployed);
});

app.MapPost("/agents/{id:int}/execute", (int id, AgentExecute payload) =>
{
    if (!agents.TryGetValue(id, out var agent))
    {
        return Results.NotFound();
    }

    if (agent.Status is not ("deployed" or "promoted"))
    {
        return Results.Conflict("agent must be deployed before execution");
    }

    var runId = $"run_{Guid.NewGuid():N}";
    var output = $"AgentPlane .NET response: summarized request '{payload.InputText[..Math.Min(80, payload.InputText.Length)]}'.";
    traces[runId] = new TraceRecord(runId, id, payload.InputText, output, 25, "success");
    return Results.Ok(new AgentExecuteResponse(runId, id, output, "success", 25));
});

app.MapGet("/agents/{id:int}", (int id) => agents.TryGetValue(id, out var agent) ? Results.Ok(agent) : Results.NotFound());

app.MapGet("/agents", () => Results.Ok(agents.Values.OrderBy(agent => agent.Id)));

app.MapPost("/tools/register", (ToolCreate payload) =>
{
    var tool = new ToolRecord(payload.Name, payload.RiskLevel, payload.AuthType, payload.AllowedRoles);
    tools[payload.Name] = tool;
    return Results.Ok(tool);
});

app.MapGet("/tools", () => Results.Ok(tools.Values.OrderBy(tool => tool.Name)));

app.MapPost("/tools/validate", (ToolValidation payload) =>
{
    if (!tools.TryGetValue(payload.ToolName, out var tool))
    {
        return Results.Ok(new ToolValidationResponse(payload.ToolName, false, $"tool '{payload.ToolName}' not found"));
    }

    if (!tool.AllowedRoles.Contains(payload.UserRole))
    {
        return Results.Ok(new ToolValidationResponse(payload.ToolName, false, $"role '{payload.UserRole}' not allowed"));
    }

    return Results.Ok(new ToolValidationResponse(payload.ToolName, true, "allowed"));
});

app.MapPost("/traces/ingest", (TraceRecord payload) =>
{
    traces[payload.RunId] = payload;
    return Results.Ok(new { status = "ingested", run_id = payload.RunId });
});

app.MapGet("/traces/{runId}", (string runId) =>
    traces.TryGetValue(runId, out var trace) ? Results.Ok(trace) : Results.NotFound());

app.MapPost("/evals/run", (EvalRequest payload) =>
{
    var score = payload.Samples.Count == 0 ? 0.0 : 1.0;
    var eval = new EvalRecord(payload.AgentId, payload.DatasetName, score, score);
    evals.Add(eval);
    return Results.Ok(eval);
});

app.MapGet("/health", () => Results.Ok(new { status = "ok", runtime = ".NET" }));

app.Run();

public partial class Program;

public sealed record AgentCreate(string Name, string Version, string Model, string Owner);
public sealed record AgentDeploy(int AgentId);
public sealed record AgentRecord(int Id, string Name, string Version, string Model, string Status, string Owner);
public sealed record AgentExecute(string InputText, string UserRole, List<Dictionary<string, object>> ToolCalls);
public sealed record AgentExecuteResponse(string RunId, int AgentId, string OutputText, string Status, int LatencyMs);
public sealed record ToolCreate(string Name, string RiskLevel, string AuthType, List<string> AllowedRoles);
public sealed record ToolRecord(string Name, string RiskLevel, string AuthType, List<string> AllowedRoles);
public sealed record ToolValidation(string UserRole, string ToolName, Dictionary<string, object> RequestedArgs);
public sealed record ToolValidationResponse(string ToolName, bool Allowed, string PolicyReason);
public sealed record TraceRecord(string RunId, int AgentId, string InputText, string OutputText, int LatencyMs, string Status);
public sealed record EvalRequest(int AgentId, string DatasetName, List<Dictionary<string, object>> Samples);
public sealed record EvalRecord(int AgentId, string DatasetName, double Score, double PassRate);
