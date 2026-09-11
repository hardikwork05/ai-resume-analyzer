from app.services.analysis_service import AnalysisService


def test_analysis_service_detects_missing_sections() -> None:
    service = AnalysisService()
    report = service.analyze_resume("John Doe\nPython, FastAPI, MongoDB\n")

    assert report.overall_score >= 0
    assert "skills" in report.weaknesses
    assert any("skills" in recommendation.lower() for recommendation in report.recommendations)
