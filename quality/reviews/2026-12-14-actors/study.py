"""Test a verb question and a responsibility question in separate editing runs."""

from pathlib import Path

from benchmarks.feedback_study import design_study, prepare_study, study_cli

HERE = Path(__file__).resolve().parent


def design(root: Path) -> None:
    """Freeze the study assignments."""
    design_study(root, HERE)


def prepare(root: Path, answers: Path) -> None:
    """Verify the draft receipts and prepare edit requests."""
    prepare_study(root, answers, HERE)


if __name__ == "__main__":
    study_cli(HERE)
