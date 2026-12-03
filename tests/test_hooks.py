"""Unit tests for the hooks"""
import os
from pathlib import Path

import pytest
from dxh_py.main import dxh_py

from hooks.post_gen_project import append_to_gitignore_file

TEMPLATE_DIR = Path(__file__).resolve().parent.parent


@pytest.fixture()
def working_directory(tmp_path):
    prev_cwd = Path.cwd()
    os.chdir(tmp_path)
    try:
        yield tmp_path
    finally:
        os.chdir(prev_cwd)


def test_append_to_gitignore_file(working_directory):
    gitignore_file = working_directory / ".gitignore"
    gitignore_file.write_text("node_modules/\n")
    append_to_gitignore_file(".envs/*")
    linesep = os.linesep.encode()
    assert gitignore_file.read_bytes() == b"node_modules/" + linesep + b".envs/*" + linesep
    assert gitignore_file.read_text() == "node_modules/\n.envs/*\n"


@pytest.fixture()
def generate_project(tmp_path):
    config_file = tmp_path / "dxh_py_config.yaml"
    config_file.write_text(f"dxh_pys_dir: {tmp_path / 'dxh_pys'}\nreplay_dir: {tmp_path / 'replay'}\n")

    def _generate(**extra_context):
        project_dir = dxh_py(
            str(TEMPLATE_DIR),
            no_input=True,
            extra_context=extra_context,
            output_dir=str(tmp_path / "output"),
            config_file=str(config_file),
        )
        return Path(project_dir)

    return _generate


def test_generation_without_docker_removes_db_backup_script(generate_project):
    project_dir = generate_project(use_docker="n")

    assert not (project_dir / "db_backup.sh").exists()
    assert not (project_dir / "local.yml").exists()


def test_generation_with_docker_and_celery_ships_db_backup_script(generate_project):
    project_dir = generate_project(use_docker="y", use_celery="y")

    backup_script = project_dir / "db_backup.sh"
    assert backup_script.is_file()
    assert "dxh_py" not in backup_script.read_text()
    tasks_module = (project_dir / project_dir.name / "setting" / "tasks.py").read_text()
    assert '"./db_backup.sh"' in tasks_module
