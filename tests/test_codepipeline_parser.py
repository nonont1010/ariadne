from pathlib import Path

from ariadne.ingest.codepipeline import CodePipelineParser
from ariadne.schema import EdgeType, NodeLabel


def test_codepipeline_emits_pipeline_stages_and_principal():
    fixture = Path(__file__).parent / "fixtures" / "codepipeline_def.json"
    parser = CodePipelineParser()
    result = parser.parse(fixture.read_text(), source_artifact="cp://acme/app-deploy.json")

    pipelines = [n for n in result.nodes if n.label == NodeLabel.PIPELINE]
    stages = [n for n in result.nodes if n.label == NodeLabel.PIPELINE_STAGE]
    principals = [n for n in result.nodes if n.label == NodeLabel.IAM_PRINCIPAL]
    contains = [e for e in result.edges if e.type == EdgeType.CONTAINS]

    assert len(pipelines) == 1
    assert len(stages) == 3
    assert len(principals) == 1

    pipeline = pipelines[0]
    assert pipeline.properties["name"] == "app-deploy"
    assert (
        pipeline.properties["execution_role_arn"]
        == "arn:aws:iam::123456789012:role/pipeline-role"
    )
    assert pipeline.properties["role_principal_id"] == (
        "urn:ecaskp:aws:123456789012:iam-role:pipeline-role"
    )

    principal = principals[0]
    assert principal.properties.get("arn") == pipeline.properties["execution_role_arn"]
    assert principal.id == pipeline.properties["role_principal_id"]

    assert len(contains) == 3
    for edge in contains:
        assert edge.source_id == pipeline.id
        assert any(s.id == edge.target_id for s in stages)

    pipeline_to_role_edges = [
        e
        for e in result.edges
        if e.source_id == pipeline.id and e.target_id == principal.id
    ]
    assert [e.type for e in pipeline_to_role_edges] == [EdgeType.ASSUMES_ROLE]