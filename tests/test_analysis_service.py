from app.services.analysis_service import AnalysisService

THIN_RESUME = "John Doe\nPython, FastAPI, MongoDB\n"

FULL_RESUME = """
Jane Doe
jane@example.com | linkedin.com/in/jane | github.com/jane

SUMMARY
Backend engineer.

SKILLS
Python, FastAPI, Docker, AWS, PostgreSQL

EXPERIENCE
Engineer, Acme (2022 to 2025)
- Cut p95 latency from 840ms to 120ms across 12 services.
- Led a team of 4 and shipped 30 releases.

PROJECTS
Built a 50,000 document search index.

EDUCATION
BSc Computer Science, 2022
"""


def test_missing_sections_are_reported_in_words_not_dict_keys():
    report = AnalysisService().analyze_resume(THIN_RESUME)

    # The report is shown to a candidate, so it must read as sentences.
    assert any("skills" in w.lower() for w in report.weaknesses)
    assert all(" " in w for w in report.weaknesses)
    assert any("skills" in r.lower() for r in report.recommendations)


def test_a_complete_resume_scores_higher_than_a_thin_one():
    thin = AnalysisService().analyze_resume(THIN_RESUME).overall_score
    full = AnalysisService().analyze_resume(FULL_RESUME).overall_score
    assert full > thin


def test_missing_contact_details_are_flagged_as_an_ats_issue():
    report = AnalysisService().analyze_resume(THIN_RESUME)
    assert any("email" in issue.lower() for issue in report.ats_issues)


def test_a_resume_without_numbers_is_told_to_quantify():
    report = AnalysisService().analyze_resume(THIN_RESUME)
    assert any("quantified" in issue.lower() or "numbers" in issue.lower() for issue in report.ats_issues)


def test_a_complete_resume_raises_no_contact_issues():
    report = AnalysisService().analyze_resume(FULL_RESUME)
    assert not any("email" in issue.lower() for issue in report.ats_issues)
    assert not any("linkedin" in issue.lower() for issue in report.ats_issues)


def test_detected_skills_are_returned_for_display():
    report = AnalysisService().analyze_resume(FULL_RESUME)
    assert "Python" in report.detected_skills
    assert "Docker" in report.detected_skills
