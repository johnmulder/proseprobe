"""Tests for configuration loading."""

from pathlib import Path

import pytest

from proseprobe.config import (
    Config,
    ConfigError,
    PerFileIgnore,
    ThresholdsConfig,
    VocabularyConfig,
    find_config_file,
    load_config,
    validate_rule_references,
)


class TestFindConfigFile:
    """Tests for find_config_file function."""

    def test_finds_proseprobe_toml(self, tmp_path: Path) -> None:
        """Test finding .proseprobe.toml file."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("[lint]")

        result = find_config_file(tmp_path)

        assert result == config_file

    def test_finds_pyproject_toml(self, tmp_path: Path) -> None:
        """Test finding pyproject.toml with proseprobe config."""
        config_file = tmp_path / "pyproject.toml"
        config_file.write_text("[tool.proseprobe]\nrules = {}")

        result = find_config_file(tmp_path)

        assert result == config_file

    def test_prefers_proseprobe_toml(self, tmp_path: Path) -> None:
        """Test that .proseprobe.toml is preferred over pyproject.toml."""
        proseprobe_toml = tmp_path / ".proseprobe.toml"
        proseprobe_toml.write_text("[lint]")

        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text("[tool.proseprobe]")

        result = find_config_file(tmp_path)

        assert result == proseprobe_toml

    def test_returns_none_if_not_found(self, tmp_path: Path) -> None:
        """Test returns None when no config file exists."""
        # Create a .git to stop search
        (tmp_path / ".git").mkdir()

        result = find_config_file(tmp_path)

        assert result is None

    def test_ignores_pyproject_without_proseprobe(self, tmp_path: Path) -> None:
        """Test ignores pyproject.toml without [tool.proseprobe]."""
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text("[project]\nname = 'test'")
        # Create a .git to stop search
        (tmp_path / ".git").mkdir()

        result = find_config_file(tmp_path)

        assert result is None

    @pytest.mark.parametrize("table", ["tool.proseprobe", "project"])
    def test_malformed_discovered_pyproject_has_config_error(
        self, tmp_path: Path, table: str
    ) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(f"[{table}]\nname = [\n")

        with pytest.raises(ConfigError) as error:
            find_config_file(tmp_path)

        assert error.value.path == pyproject
        assert str(pyproject) in str(error.value)
        assert "Invalid value" in error.value.message

    def test_unreadable_discovered_pyproject_has_config_error(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text("[tool.proseprobe]\n")

        def denied_reader(_path: Path, _mode: str) -> None:
            raise PermissionError("read denied")

        monkeypatch.setattr("proseprobe.config.open", denied_reader, raising=False)

        with pytest.raises(ConfigError) as error:
            find_config_file(tmp_path)

        assert error.value.path == pyproject
        assert "read denied" in error.value.message

    @pytest.mark.parametrize("git_marker", ["directory", "file"])
    def test_starting_git_root_stops_before_parent_config(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, git_marker: str
    ) -> None:
        home = tmp_path / "home"
        user_config = home / ".config" / "proseprobe" / "config.toml"
        user_config.parent.mkdir(parents=True)
        user_config.write_text("select = ['G001']\n")
        monkeypatch.setattr(Path, "home", classmethod(lambda _cls: home))
        parent_config = tmp_path / ".proseprobe.toml"
        parent_config.write_text("select = ['V001']\n")
        root = tmp_path / "repo"
        root.mkdir()
        if git_marker == "directory":
            (root / ".git").mkdir()
        else:
            (root / ".git").write_text("gitdir: /unused/worktree\n")

        assert find_config_file(root) == user_config

    @pytest.mark.parametrize("git_marker", ["directory", "file"])
    @pytest.mark.parametrize("config_name", [".proseprobe.toml", "pyproject.toml"])
    def test_current_config_precedes_git_boundary_and_user_config(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
        git_marker: str,
        config_name: str,
    ) -> None:
        home = tmp_path / "home"
        user_config = home / ".config" / "proseprobe" / "config.toml"
        user_config.parent.mkdir(parents=True)
        user_config.write_text("select = ['G001']\n")
        monkeypatch.setattr(Path, "home", classmethod(lambda _cls: home))
        (tmp_path / ".proseprobe.toml").write_text("select = ['V001']\n")
        root = tmp_path / "repo"
        root.mkdir()
        if git_marker == "directory":
            (root / ".git").mkdir()
        else:
            (root / ".git").write_text("gitdir: /unused/worktree\n")
        current_config = root / config_name
        current_config.write_text("[tool.proseprobe]\nselect = ['C001']\n")

        assert find_config_file(root) == current_config

    @pytest.mark.parametrize("git_marker", ["directory", "file"])
    def test_nested_discovery_includes_root_but_not_parent(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, git_marker: str
    ) -> None:
        home = tmp_path / "home"
        monkeypatch.setattr(Path, "home", classmethod(lambda _cls: home))
        (tmp_path / ".proseprobe.toml").write_text("select = ['V001']\n")
        root = tmp_path / "repo"
        nested = root / "docs" / "nested"
        nested.mkdir(parents=True)
        if git_marker == "directory":
            (root / ".git").mkdir()
        else:
            (root / ".git").write_text("gitdir: /unused/worktree\n")
        root_config = root / ".proseprobe.toml"
        root_config.write_text("select = ['G001']\n")

        assert find_config_file(nested) == root_config
        root_config.unlink()
        assert find_config_file(nested) is None

    def test_explicit_config_can_cross_discovery_boundary(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config_path = tmp_path / "outside.toml"
        config_path.write_text("select = ['V001']\n")
        root = tmp_path / "repo"
        root.mkdir()
        (root / ".git").mkdir()
        monkeypatch.chdir(root)

        assert load_config(config_path).source_path == config_path
        assert load_config(config_path).select == ["V001"]

    def test_searches_parent_directories(self, tmp_path: Path) -> None:
        """Test that config is found in parent directories."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("[lint]")

        subdir = tmp_path / "subdir" / "deep"
        subdir.mkdir(parents=True)

        result = find_config_file(subdir)

        assert result == config_file

    def test_does_not_use_parent_pyproject(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test that parent pyproject.toml is not used for auto-discovery."""
        # Avoid accidentally picking up a real user-level config file.
        home = tmp_path / "home"
        home.mkdir()
        monkeypatch.setenv("HOME", str(home))

        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text("[tool.proseprobe]\nselect = ['V001']\n")
        (tmp_path / ".git").mkdir()

        subdir = tmp_path / "subdir"
        subdir.mkdir()

        result = find_config_file(subdir)

        assert result is None


class TestLoadConfig:
    """Tests for load_config function."""

    def test_load_proseprobe_toml(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test loading .proseprobe.toml."""
        monkeypatch.chdir(tmp_path)
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("""
select = ["V001", "V002"]
ignore = ["S001"]
severity = "warning"
""")

        config = load_config(config_file)

        assert isinstance(config, Config)
        assert config.select == ["V001", "V002"]
        assert config.ignore == ["S001"]

    def test_load_pyproject_toml(self, tmp_path: Path) -> None:
        """Test loading pyproject.toml."""
        config_file = tmp_path / "pyproject.toml"
        config_file.write_text("""
[project]
name = "test"

[tool.proseprobe]
select = ["G001"]
""")

        config = load_config(config_file)

        assert isinstance(config, Config)
        assert config.select == ["G001"]

    def test_load_no_config(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Test loading with no config returns defaults."""
        monkeypatch.chdir(tmp_path)
        # Create .git to stop search
        (tmp_path / ".git").mkdir()

        config = load_config(None)

        assert isinstance(config, Config)
        assert config.profile is None
        assert config.severity == "warning"
        assert config.markdown_anchor_style == "off"
        assert config.source_path is None

    def test_local_link_context_is_off_by_default(self) -> None:
        config = Config()

        assert config.local_links is False
        assert config.project_root is None
        assert config.local_link_exclude == []

    def test_local_link_root_is_resolved_against_config_source(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config_dir = tmp_path / "settings"
        config_dir.mkdir()
        project = tmp_path / "project"
        project.mkdir()
        config_path = config_dir / "config.toml"
        config_path.write_text(
            'local_links = true\nproject_root = "../project"\n'
            'local_link_exclude = ["generated/**"]\n'
        )
        unrelated = tmp_path / "unrelated"
        unrelated.mkdir()
        monkeypatch.chdir(unrelated)

        config = load_config(config_path)

        assert config.local_links is True
        assert config.project_root == str(project.resolve())
        assert config.local_link_exclude == ["generated/**"]

    @pytest.mark.parametrize(
        "settings",
        [
            "local_links = true\n",
            'local_links = "true"\n',
            "project_root = 1\n",
            'project_root = ""\n',
            'project_root = "missing"\n',
            "local_link_exclude = true\n",
            "local_link_exclude = [1]\n",
        ],
    )
    def test_invalid_local_link_context_has_config_error(
        self, tmp_path: Path, settings: str
    ) -> None:
        config_path = tmp_path / "config.toml"
        config_path.write_text(settings)

        with pytest.raises(
            ConfigError, match=r"local_links|project_root|local_link_exclude"
        ) as error:
            load_config(config_path)

        assert "unknown configuration key" not in error.value.message

    def test_project_root_must_be_directory(self, tmp_path: Path) -> None:
        root_file = tmp_path / "file.md"
        root_file.write_text("Content.\n")
        config_path = tmp_path / "config.toml"
        config_path.write_text('project_root = "file.md"\n')

        with pytest.raises(ConfigError, match=r"project_root.*directory"):
            load_config(config_path)

    def test_unknown_local_link_option_keeps_key_validation(
        self, tmp_path: Path
    ) -> None:
        config_path = tmp_path / "config.toml"
        config_path.write_text('local_link_excludes = ["generated/**"]\n')

        with pytest.raises(
            ConfigError, match=r"unknown configuration key.*local_link_excludes"
        ):
            load_config(config_path)

    def test_direct_config_rejects_relative_project_root(self) -> None:
        from proseprobe.core.linter import Linter

        config = Config(local_links=True, project_root="relative")

        with pytest.raises(ConfigError, match=r"project_root.*absolute"):
            Linter(config)

    @pytest.mark.parametrize("invalid", [True, "generated/**", [1]])
    def test_direct_config_rejects_invalid_local_link_exclusions(
        self, invalid: object
    ) -> None:
        from proseprobe.core.linter import Linter

        config = Config()
        config.local_link_exclude = invalid  # type: ignore[assignment]

        with pytest.raises(ConfigError, match="local_link_exclude"):
            Linter(config)

    def test_profile_supplies_policy_defaults(self, tmp_path: Path) -> None:
        """A profile should fill policy keys omitted from configuration."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('profile = "academic"\n')

        config = load_config(config_file)

        assert config.profile == "academic"
        assert "G011" in config.select
        assert "V008" not in config.select
        assert config.severity == "info"
        assert config.min_confidence == "medium"

    def test_explicit_policy_overrides_profile_defaults(self, tmp_path: Path) -> None:
        """Explicit config policy should take precedence over its profile."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text(
            'profile = "business"\n'
            'select = ["V001"]\n'
            'ignore = ["V002"]\n'
            'minimum_severity = "error"\n'
            'min_confidence = "high"\n\n'
            '[severity]\nV001 = "warning"\n'
        )

        config = load_config(config_file)

        assert config.profile == "business"
        assert config.select == ["V001"]
        assert config.ignore == ["V002"]
        assert config.severity == "error"
        assert config.min_confidence == "high"
        assert config.severity_overrides == {"V001": "warning"}

    def test_loads_profile_from_pyproject(self, tmp_path: Path) -> None:
        """Profiles should work in the pyproject configuration form."""
        config_file = tmp_path / "pyproject.toml"
        config_file.write_text('[tool.proseprobe]\nprofile = "technical-docs"\n')

        config = load_config(config_file)

        assert config.profile == "technical-docs"
        assert "C001" in config.select
        assert config.min_confidence == "low"

    @pytest.mark.parametrize("value", ["missing", 1, ["general"]])
    def test_rejects_invalid_profile(self, tmp_path: Path, value: object) -> None:
        """Profile values should be known names encoded as strings."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text(f"profile = {value!r}\n")

        with pytest.raises(ConfigError, match="profile"):
            load_config(config_file)

    def test_unknown_profile_suggests_close_match(self, tmp_path: Path) -> None:
        """A near-miss profile should suggest the supported spelling."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('profile = "technical-doc"\n')

        with pytest.raises(ConfigError, match="did you mean 'technical-docs'"):
            load_config(config_file)

    def test_records_explicit_config_path(self, tmp_path: Path) -> None:
        """Loaded configuration should retain its source path."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("select = ['V']\n")

        config = load_config(config_file)

        assert config.source_path == config_file

    def test_records_discovered_config_path(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        """Auto-discovered configuration should retain its source path."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("select = ['V']\n")
        monkeypatch.chdir(tmp_path)

        config = load_config()

        assert config.source_path == config_file

    def test_load_config_with_vocabulary(self, tmp_path: Path) -> None:
        """Test loading custom vocabulary config."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("""
[vocabulary]
additional = ["synergy", "leverage"]
allowed = ["delve"]
""")

        config = load_config(config_file)

        assert isinstance(config, Config)
        assert config.vocabulary.additional == ["synergy", "leverage"]
        assert config.vocabulary.allowed == ["delve"]

    def test_load_severity_overrides_table(self, tmp_path: Path) -> None:
        """Test parsing severity overrides table."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("""
[tool.proseprobe]
select = ["V"]

[tool.proseprobe.severity]
V001 = "error"
""")

        config = load_config(config_file)

        assert config.severity == "warning"
        assert config.severity_overrides["V001"] == "error"

    def test_load_invalid_toml(self, tmp_path: Path) -> None:
        """Test loading invalid TOML raises error."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("invalid [ toml ][")

        with pytest.raises(ConfigError):
            load_config(config_file)

    def test_invalid_min_confidence_raises_config_error(self, tmp_path: Path) -> None:
        """Invalid confidence values should fail fast."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe]\nmin_confidence = "certain"\n')

        with pytest.raises(ConfigError):
            load_config(config_file)

    def test_invalid_threshold_type_raises_config_error(self, tmp_path: Path) -> None:
        """Threshold values should be integers."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe.thresholds]\nrule_of_three = "many"\n')

        with pytest.raises(ConfigError):
            load_config(config_file)

    def test_invalid_include_type_raises_config_error(self, tmp_path: Path) -> None:
        """Include patterns should be a list of strings."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe]\ninclude = "*.md"\n')

        with pytest.raises(ConfigError):
            load_config(config_file)

    def test_invalid_severity_override_raises_config_error(
        self, tmp_path: Path
    ) -> None:
        """Severity override values should be known severity names."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe.severity]\nV001 = "critical"\n')

        with pytest.raises(ConfigError):
            load_config(config_file)

    @pytest.mark.parametrize(
        ("config_text", "expected"),
        [
            ('selec = ["V"]\n', "selec"),
            ('[vocabulary]\nadditionl = ["synergy"]\n', "vocabulary.additionl"),
            ("[thresholds]\nrule_of_ther = 3\n", "thresholds.rule_of_ther"),
            (
                '[[per-file-ignores]]\npattern = "docs/**"\nignores = ["V001"]\n',
                "per-file-ignores[0].ignores",
            ),
        ],
    )
    def test_unknown_keys_raise_config_error(
        self, tmp_path: Path, config_text: str, expected: str
    ) -> None:
        """Unknown keys should identify the ineffective setting."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text(config_text)

        with pytest.raises(ConfigError) as exc_info:
            load_config(config_file)
        assert expected in str(exc_info.value)

    def test_unknown_key_suggests_close_match(self, tmp_path: Path) -> None:
        """Likely key typos should include the supported spelling."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('min_confidnce = "high"\n')

        with pytest.raises(ConfigError, match="did you mean 'min_confidence'"):
            load_config(config_file)

    @pytest.mark.parametrize(
        "threshold",
        [
            "rule_of_three",
            "inline_header_lists",
            "bold_overuse",
            "em_dash_overuse",
            "nominalization_overload",
            "passive_voice_overuse",
            "sentence_length_max",
            "citation_name_drop",
            "anaphora_abuse",
            "gerund_fragment_litany",
            "historical_analogy_stacking",
            "short_punchy_fragments",
            "invented_concept_labels",
            "wall_of_text_sentences",
        ],
    )
    @pytest.mark.parametrize("value", [0, -1])
    def test_thresholds_must_be_positive(
        self, tmp_path: Path, threshold: str, value: int
    ) -> None:
        """Thresholds that can never trigger should fail fast."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text(f"[thresholds]\n{threshold} = {value}\n")

        with pytest.raises(ConfigError, match="must be a positive integer"):
            load_config(config_file)

    def test_boolean_threshold_is_not_an_integer(self, tmp_path: Path) -> None:
        """TOML booleans should not pass integer threshold validation."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("[thresholds]\nrule_of_three = true\n")

        with pytest.raises(ConfigError, match="must be a positive integer"):
            load_config(config_file)

    @pytest.mark.parametrize("pattern", ["", "   "])
    def test_per_file_ignore_pattern_must_not_be_blank(
        self, tmp_path: Path, pattern: str
    ) -> None:
        """A per-file override must identify files."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text(
            f'[[per-file-ignores]]\npattern = "{pattern}"\nignore = ["V001"]\n'
        )

        with pytest.raises(ConfigError, match="pattern must not be blank"):
            load_config(config_file)

    def test_minimum_severity_combines_with_overrides(self, tmp_path: Path) -> None:
        """The unambiguous minimum key should coexist with an override table."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text(
            '[tool.proseprobe]\nminimum_severity = "info"\n\n'
            '[tool.proseprobe.severity]\nV001 = "error"\nS001 = "off"\n'
        )

        config = load_config(config_file)

        assert config.severity == "info"
        assert config.severity_overrides == {"V001": "error", "S001": "off"}

    def test_legacy_scalar_severity_remains_supported(self, tmp_path: Path) -> None:
        """Existing scalar severity configurations should still load."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('severity = "error"\n')

        config = load_config(config_file)

        assert config.severity == "error"
        assert config.severity_overrides == {}

    def test_two_minimum_severity_keys_are_rejected(self, tmp_path: Path) -> None:
        """Legacy and replacement minimum keys should not compete silently."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('severity = "warning"\nminimum_severity = "info"\n')

        with pytest.raises(ConfigError, match="cannot be used together"):
            load_config(config_file)


class TestConfig:
    """Tests for Config class."""

    def test_default_values(self) -> None:
        """Test default configuration values."""
        config = Config()

        assert config.profile is None
        assert config.select == ["V", "S", "T", "G", "C", "M"]
        assert config.ignore == []
        assert config.severity == "warning"
        assert ".venv/**" in config.exclude
        assert "*.md" in config.include
        assert "*.mdx" in config.include
        assert "*.markdown" in config.include

    def test_custom_values(self) -> None:
        """Test custom configuration values."""
        config = Config(
            select=["V001", "V002"],
            ignore=["S001"],
            severity="error",
        )

        assert config.select == ["V001", "V002"]
        assert config.ignore == ["S001"]
        assert config.severity == "error"

    def test_default_thresholds(self) -> None:
        """Test default threshold values."""
        config = Config()

        assert config.thresholds.rule_of_three == 3
        assert config.thresholds.inline_header_lists == 3
        assert config.thresholds.bold_overuse == 3
        assert config.thresholds.em_dash_overuse == 5
        assert config.thresholds.wall_of_text_sentences == 6

    def test_load_thresholds_config(self, tmp_path: Path) -> None:
        """Test loading custom thresholds from config file."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("""
[thresholds]
rule_of_three = 5
inline_header_lists = 4
bold_overuse = 2
em_dash_overuse = 10
wall_of_text_sentences = 8
""")

        config = load_config(config_file)

        assert config.thresholds.rule_of_three == 5
        assert config.thresholds.inline_header_lists == 4
        assert config.thresholds.bold_overuse == 2
        assert config.thresholds.em_dash_overuse == 10
        assert config.thresholds.wall_of_text_sentences == 8

    def test_partial_thresholds_config(self, tmp_path: Path) -> None:
        """Test loading partial thresholds uses defaults for missing values."""
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text("""
[thresholds]
rule_of_three = 10
""")

        config = load_config(config_file)

        assert config.thresholds.rule_of_three == 10
        assert config.thresholds.inline_header_lists == 3  # default
        assert config.thresholds.bold_overuse == 3  # default
        assert config.thresholds.em_dash_overuse == 5  # default


class TestRuleReferenceValidation:
    """Tests for registry-aware configuration validation."""

    def test_normalizes_and_deduplicates_rule_references(self) -> None:
        """Accepted IDs and categories should have one canonical form."""
        config = Config(
            select=["v", "v001", "V001"],
            ignore=["s001", "S001"],
            severity_overrides={"v001": "error"},
            per_file_ignores=[PerFileIgnore("docs/**", ["s", "S001", "s"])],
        )

        validate_rule_references(config, {"V001", "S001"})

        assert config.select == ["V", "V001"]
        assert config.ignore == ["S001"]
        assert config.severity_overrides == {"V001": "error"}
        assert config.per_file_ignores[0].ignore == ["S", "S001"]

    @pytest.mark.parametrize(
        ("config", "field"),
        [
            (Config(select=["V01"]), "select"),
            (Config(select=["V"], ignore=["X999"]), "ignore"),
            (
                Config(
                    select=["V"],
                    per_file_ignores=[PerFileIgnore("docs/**", ["X"])],
                ),
                "per-file-ignores[0].ignore",
            ),
        ],
    )
    def test_rejects_unknown_rule_references(self, config: Config, field: str) -> None:
        """Every rule selector should resolve against the complete registry."""
        with pytest.raises(ConfigError) as exc_info:
            validate_rule_references(config, {"V001", "S001"})

        assert field in str(exc_info.value)

    def test_unknown_rule_reference_suggests_close_match(self) -> None:
        """Likely rule ID typos should suggest a registered ID."""
        config = Config(select=["V01"])

        with pytest.raises(ConfigError, match="did you mean 'V001'"):
            validate_rule_references(config, {"V001", "S001"})

    def test_severity_override_requires_full_rule_id(self) -> None:
        """Category severity overrides should not imply unsupported behavior."""
        config = Config(select=["V"], severity_overrides={"v": "error"})

        with pytest.raises(ConfigError, match=r"severity\.V"):
            validate_rule_references(config, {"V001", "S001"})

    def test_severity_override_rejects_case_collision(self) -> None:
        """Case variants should not silently compete for one rule."""
        config = Config(
            select=["V"],
            severity_overrides={"V001": "error", "v001": "warning"},
        )

        with pytest.raises(ConfigError, match="duplicate severity override"):
            validate_rule_references(config, {"V001", "S001"})

    def test_inactive_registered_rule_is_valid(self) -> None:
        """Validation should use the registry rather than active selection."""
        config = Config(select=["V001"], ignore=["s001"])

        validate_rule_references(config, {"V001", "S001"})

        assert config.ignore == ["S001"]


class TestThresholdsConfig:
    """Tests for ThresholdsConfig class."""

    def test_default_values(self) -> None:
        """Test default threshold values."""
        thresholds = ThresholdsConfig()

        assert thresholds.rule_of_three == 3
        assert thresholds.inline_header_lists == 3
        assert thresholds.bold_overuse == 3
        assert thresholds.em_dash_overuse == 5
        assert thresholds.wall_of_text_sentences == 6

    def test_custom_values(self) -> None:
        """Test custom threshold values."""
        thresholds = ThresholdsConfig(
            rule_of_three=10,
            inline_header_lists=5,
            bold_overuse=4,
            em_dash_overuse=8,
            wall_of_text_sentences=9,
        )

        assert thresholds.rule_of_three == 10
        assert thresholds.inline_header_lists == 5
        assert thresholds.bold_overuse == 4
        assert thresholds.em_dash_overuse == 8
        assert thresholds.wall_of_text_sentences == 9


class TestVocabularyConfig:
    """Tests for VocabularyConfig class."""

    def test_default_allowed_phrases(self) -> None:
        vocab = VocabularyConfig()
        assert "All notable changes" in vocab.allowed_phrases
        assert "Critical issue" in vocab.allowed_phrases

    def test_custom_allowed_phrases(self) -> None:
        vocab = VocabularyConfig(allowed_phrases=["my custom phrase"])
        assert vocab.allowed_phrases == ["my custom phrase"]


class TestMinConfidenceConfig:
    """Tests for min_confidence config option."""

    def test_default_min_confidence(self) -> None:
        config = Config()
        assert config.min_confidence == "low"

    def test_load_min_confidence_from_toml(self, tmp_path: Path) -> None:
        config_file = tmp_path / ".proseprobe.toml"
        config_file.write_text('[tool.proseprobe]\nmin_confidence = "medium"\n')
        config = load_config(config_file)
        assert config.min_confidence == "medium"


@pytest.mark.parametrize(
    ("content", "message"),
    [
        (b'tool = "wrong"', "tool must be a table"),
        (b"tool = []", "tool must be a table"),
        (b'[tool]\nproseprobe = "general"', "tool.proseprobe must be a table"),
        (b"[tool]\nproseprobe = []", "tool.proseprobe must be a table"),
        (b"\xff", "utf-8"),
    ],
)
def test_invalid_config_containers_and_encoding(
    tmp_path: Path, content: bytes, message: str
) -> None:
    for filename in ("pyproject.toml", ".proseprobe.toml"):
        config_file = tmp_path / filename
        config_file.write_bytes(content)
        if filename == "pyproject.toml":
            with pytest.raises(ConfigError, match=message) as discovered:
                find_config_file(tmp_path)
            assert discovered.value.path == config_file
        with pytest.raises(ConfigError, match=message) as explicit:
            load_config(config_file)
        assert explicit.value.path == config_file


@pytest.mark.parametrize(
    "pattern", ["/docs/*.md", "", " ", "**.md", "docs/a**b", r"\u0000"]
)
def test_include_patterns_require_relative_nonblank_globs(
    tmp_path: Path, pattern: str
) -> None:
    path = tmp_path / "config.toml"
    path.write_text(f'include = ["{pattern}"]')
    with pytest.raises(ConfigError, match="include"):
        load_config(path)


@pytest.mark.parametrize("key", ["allowed", "additional", "allowed_phrases"])
@pytest.mark.parametrize("blank", ["", "  "])
def test_blank_vocabulary_cannot_match_every_position(
    tmp_path: Path, key: str, blank: str
) -> None:
    path = tmp_path / "config.toml"
    path.write_text(f'[vocabulary]\n{key} = ["{blank}"]')
    with pytest.raises(ConfigError, match=f"vocabulary.{key}"):
        load_config(path)
