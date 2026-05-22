from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CHAPTER = PROJECT_ROOT / "docs" / "chapter_6_system_evaluation.md"


def test_chapter_6_markdown_exists_and_contains_core_sections() -> None:
    content = CHAPTER.read_text(encoding="utf-8")

    assert "# Chapter Six: System Evaluation" in content
    assert "## 6.1 Test Plan" in content
    assert "## 6.2 Test Case Evaluation and Results" in content
    assert "## 6.3 Discussion and Next Steps" in content


def test_chapter_6_covers_dermacare_specific_test_groups() -> None:
    content = CHAPTER.read_text(encoding="utf-8")

    for heading in (
        "Authentication and Role-Based Access",
        "Clinic Management",
        "Case and Analysis Workflow",
        "AI Inference and Image Quality Assessment",
        "Super Admin Management",
        "Frontend Test Cases by Page",
    ):
        assert heading in content
