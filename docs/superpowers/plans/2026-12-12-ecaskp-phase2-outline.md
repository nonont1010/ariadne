# ECASKP Phase 2 outline

Scope from the SRS: bitemporal snapshots, pre-deployment change impact analysis (CIA),
identity resolution, and two-way SAP LeanIX Meta Model v4 sync. This is an outline; each
milestone gets its own detailed plan before work starts.

## Starting point

- The graph is saved between runs, but holds only the current state.
- Snapshots store node properties over time, not edges.
- Parsers emit only `PROVISIONS` and `CONTAINS`. There are no resource-to-resource
  dependencies, so impact analysis would have nothing to traverse.

## Milestones

| # | Deliverable | Done when |
|---|-------------|-----------|
| 2.0 | Dependency edges from Terraform plan `configuration` references (and pipeline to IAM role) | A change to a security group or role reaches the resources that use it |
| 2.1 | `ariadne impact PLAN --db`: changed resources from plan actions, then upstream and downstream traversal (`FR-ITIL-02`) | Lists changed and affected nodes for create, update, delete and replace, without altering the saved graph |
| 2.2 | Graph history: validity intervals on nodes and edges, point-in-time query (`FR-ITIL-04`) | The graph at time T can be rebuilt, and removed resources are closed instead of lingering |
| 2.3 | Identity resolution: `ExternalIdentityMap`, explicit tag match, then naming heuristic, then manual override | Each match records its rule and confidence; ambiguous matches are never applied automatically |
| 2.4 | LeanIX adapter, inbound only: applications and lifecycle into the graph | Passes against recorded fixtures; flags active resources on an end-of-life application |
| 2.5 | LeanIX outbound: `ITComponent` and `Interface` changes staged in a review queue | Nothing is written to LeanIX without approval |

2.0 to 2.3 need no LeanIX access.

## Open decisions

- **LeanIX access.** 2.4 can be built on fixtures, but 2.4 and 2.5 need a real workspace to
  verify, with write access for 2.5. A read-only demo workspace is not enough for that.
- **Incident collisions** in `FR-ITIL-02` need an ITSM source. Proposed: defer.
- **Deferred from Phase 1:** CloudFormation, CDK and AST parsers, and IAM effective-permission
  pathfinding.
