# AgentPlane .NET API

This is a C# minimal API wrapper for the AgentPlane control-plane contract. It implements the same 12 core APIs as the Python FastAPI service so the resume claim can honestly say Python/C# APIs.

Run with the .NET 8 SDK:

```bash
dotnet test apps/api-dotnet/AgentPlane.Api.Tests/AgentPlane.Api.Tests.csproj
dotnet run --project apps/api-dotnet/AgentPlane.Api/AgentPlane.Api.csproj
```
