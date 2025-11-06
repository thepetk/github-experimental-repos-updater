#!/usr/bin/env python3

import os
import sys
from typing import Any
import pytest
from unittest.mock import Mock, MagicMock, patch
from github import GithubException

# Set required environment variables before importing main
os.environ.setdefault("GITHUB_TOKEN", "test_token")
os.environ.setdefault("GITHUB_ORG", "test_org")

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from main import GithubProvider, main, GITHUB_ORG, README_CONTENT, BRANCH_NAME


class TestGithubProviderInit:
    """
    Handles all test cases for GithubProvider.__init__ method
    """

    @patch("main.Github")
    def test_init_with_default_token(self, mock_github: "MagicMock") -> "None":
        provider = GithubProvider()

        assert mock_github.called
        assert hasattr(provider, "cl")

    @patch("main.Github")
    def test_init_with_custom_token(self, mock_github: "MagicMock") -> "None":
        custom_token = "custom_test_token"
        provider = GithubProvider(token=custom_token)

        mock_github.assert_called_once_with(custom_token)
        assert hasattr(provider, "cl")


class TestGithubProviderGetOrganization:
    """
    Handles all test cases for GithubProvider.get_organization method
    """

    @patch("main.Github")
    def test_get_organization_default(self, mock_github: "MagicMock") -> "None":
        mock_org = Mock()
        mock_github_instance = mock_github.return_value
        mock_github_instance.get_organization.return_value = mock_org

        provider = GithubProvider()
        result = provider.get_organization()

        # verify get_organization was called with default GITHUB_ORG
        mock_github_instance.get_organization.assert_called_once_with(GITHUB_ORG)
        assert result == mock_org

    @patch("main.Github")
    def test_get_organization_custom(self, mock_github: "MagicMock") -> "None":
        custom_org = "custom-org"
        mock_org = Mock()
        mock_github_instance = mock_github.return_value
        mock_github_instance.get_organization.return_value = mock_org

        provider = GithubProvider()
        result = provider.get_organization(org_name=custom_org)

        # verify get_organization was called with custom org name
        mock_github_instance.get_organization.assert_called_once_with(custom_org)
        assert result == mock_org


class TestGithubProviderGetDefaultBranch:
    """
    handles all test cases for GithubProvider.get_default_branch method
    """

    @patch("main.Github")
    def test_get_default_branch(self, mock_github: "MagicMock") -> "None":
        mock_repo = Mock()
        mock_repo.default_branch = "main"

        provider = GithubProvider()
        result = provider.get_default_branch(mock_repo)

        assert result == "main"

    @patch("main.Github")
    def test_get_default_branch_master(self, mock_github: "MagicMock") -> "None":
        mock_repo = Mock()
        mock_repo.default_branch = "master"

        provider = GithubProvider()
        result = provider.get_default_branch(mock_repo)
        assert result == "master"


class TestGithubProviderUpdateReadmeInRepo:
    """
    handles all test cases for GithubProvider.update_readme_in_repo method
    """

    @patch("main.Github")
    def test_update_readme_creates_new_file(
        self, mock_github: "MagicMock", capsys: "Any"
    ) -> "None":
        mock_repo = Mock()
        mock_repo.full_name = "test-org/test-repo"
        mock_repo.default_branch = "main"

        mock_ref = Mock()
        mock_ref.object.sha = "abc123"
        mock_repo.get_git_ref.return_value = mock_ref

        mock_repo.get_contents.side_effect = GithubException(
            404, "Not Found", headers={}
        )

        mock_pr = Mock()
        mock_pr.html_url = "https://github.com/test-org/test-repo/pull/1"
        mock_repo.create_pull.return_value = mock_pr

        provider = GithubProvider()
        result = provider.update_readme_in_repo(mock_repo, README_CONTENT, BRANCH_NAME)

        # verify branch was created
        mock_repo.create_git_ref.assert_called_once_with(
            ref=f"refs/heads/{BRANCH_NAME}", sha="abc123"
        )

        mock_repo.create_file.assert_called_once()
        assert mock_repo.create_file.call_args[1]["path"] == "README.md"
        assert mock_repo.create_file.call_args[1]["content"] == README_CONTENT
        assert mock_repo.create_file.call_args[1]["branch"] == BRANCH_NAME

        mock_repo.create_pull.assert_called_once()
        assert result is True

        captured = capsys.readouterr()
        assert "Processing repository: test-org/test-repo" in captured.out
        assert "Created new README.md" in captured.out

    @patch("main.Github")
    def test_update_readme_updates_existing_file(
        self, mock_github: "MagicMock", capsys: "Any"
    ) -> "None":
        mock_repo = Mock()
        mock_repo.full_name = "test-org/test-repo"
        mock_repo.default_branch = "main"

        mock_ref = Mock()
        mock_ref.object.sha = "abc123"
        mock_repo.get_git_ref.return_value = mock_ref

        mock_readme = Mock()
        mock_readme.sha = "readme_sha_123"
        # Mock the decoded_content attribute to return bytes
        existing_readme_content = "# Existing README\n\nSome content"
        mock_readme.decoded_content = existing_readme_content.encode("utf-8")
        mock_repo.get_contents.return_value = mock_readme

        mock_pr = Mock()
        mock_pr.html_url = "https://github.com/test-org/test-repo/pull/1"
        mock_repo.create_pull.return_value = mock_pr

        provider = GithubProvider()
        result = provider.update_readme_in_repo(mock_repo, README_CONTENT, BRANCH_NAME)

        mock_repo.update_file.assert_called_once()
        assert mock_repo.update_file.call_args[1]["path"] == "README.md"
        # Content should now be the README_CONTENT prepended to existing content
        expected_content = f"{README_CONTENT}\n\n{existing_readme_content}"
        assert mock_repo.update_file.call_args[1]["content"] == expected_content
        assert mock_repo.update_file.call_args[1]["branch"] == BRANCH_NAME
        assert mock_repo.update_file.call_args[1]["sha"] == "readme_sha_123"

        mock_repo.create_pull.assert_called_once()
        assert result is True

        captured = capsys.readouterr()
        assert "Updated existing README.md" in captured.out

    @patch("main.Github")
    def test_update_readme_deletes_existing_branch(
        self, mock_github: "MagicMock", capsys: "Any"
    ) -> "None":
        mock_repo = Mock()
        mock_repo.full_name = "test-org/test-repo"
        mock_repo.default_branch = "main"

        mock_default_ref = Mock()
        mock_default_ref.object.sha = "abc123"

        mock_existing_branch = Mock()

        def get_git_ref_side_effect(ref):
            if ref == "heads/main":
                return mock_default_ref
            elif ref == f"heads/{BRANCH_NAME}":
                return mock_existing_branch

        mock_repo.get_git_ref.side_effect = get_git_ref_side_effect

        mock_readme = Mock()
        mock_readme.sha = "readme_sha"
        # Mock the decoded_content attribute to return bytes
        existing_readme_content = "# Test README"
        mock_readme.decoded_content = existing_readme_content.encode("utf-8")
        mock_repo.get_contents.return_value = mock_readme

        mock_pr = Mock()
        mock_pr.html_url = "https://github.com/test-org/test-repo/pull/1"
        mock_repo.create_pull.return_value = mock_pr

        provider = GithubProvider()
        _ = provider.update_readme_in_repo(mock_repo, README_CONTENT, BRANCH_NAME)

        mock_existing_branch.delete.assert_called_once()

        captured = capsys.readouterr()
        assert (
            f"Branch '{BRANCH_NAME}' already exists, deleting it first" in captured.out
        )

    @patch("main.Github")
    def test_update_readme_pr_already_exists(
        self, mock_github: "MagicMock", capsys: "Any"
    ) -> "None":
        mock_repo = Mock()
        mock_repo.full_name = "test-org/test-repo"
        mock_repo.default_branch = "main"

        mock_ref = Mock()
        mock_ref.object.sha = "abc123"
        mock_repo.get_git_ref.return_value = mock_ref

        mock_readme = Mock()
        mock_readme.sha = "readme_sha"
        # Mock the decoded_content attribute to return bytes
        existing_readme_content = "# Existing README"
        mock_readme.decoded_content = existing_readme_content.encode("utf-8")
        mock_repo.get_contents.return_value = mock_readme

        mock_repo.create_pull.side_effect = GithubException(
            422, "A pull request already exists", headers={}
        )

        provider = GithubProvider()
        result = provider.update_readme_in_repo(mock_repo, README_CONTENT, BRANCH_NAME)

        assert result is True

        captured = capsys.readouterr()
        assert f"Pull request already exists for branch '{BRANCH_NAME}'" in captured.out

    @patch("main.Github")
    def test_update_readme_github_exception_on_readme(
        self, mock_github: "MagicMock"
    ) -> "None":
        mock_repo = Mock()
        mock_repo.full_name = "test-org/test-repo"
        mock_repo.default_branch = "main"

        mock_ref = Mock()
        mock_ref.object.sha = "abc123"
        mock_repo.get_git_ref.return_value = mock_ref

        mock_repo.get_contents.side_effect = GithubException(
            403, "Forbidden", headers={}
        )

        provider = GithubProvider()

        with pytest.raises(GithubException):
            provider.update_readme_in_repo(mock_repo, README_CONTENT, BRANCH_NAME)

    @patch("main.Github")
    def test_update_readme_github_exception_on_pr(
        self, mock_github: "MagicMock"
    ) -> "None":
        mock_repo = Mock()
        mock_repo.full_name = "test-org/test-repo"
        mock_repo.default_branch = "main"

        mock_ref = Mock()
        mock_ref.object.sha = "abc123"
        mock_repo.get_git_ref.return_value = mock_ref

        mock_readme = Mock()
        mock_readme.sha = "readme_sha"
        # Mock the decoded_content attribute to return bytes
        existing_readme_content = "# Test README"
        mock_readme.decoded_content = existing_readme_content.encode("utf-8")
        mock_repo.get_contents.return_value = mock_readme

        mock_repo.create_pull.side_effect = GithubException(
            403, "Forbidden", headers={}
        )

        provider = GithubProvider()

        with pytest.raises(GithubException):
            provider.update_readme_in_repo(mock_repo, README_CONTENT, BRANCH_NAME)


class TestMainFunction:
    """
    Handles all test cases for main function
    """

    @patch("main.GithubProvider")
    def test_main_processes_all_repos(
        self, mock_provider_class: "MagicMock", capsys: "Any"
    ) -> "None":
        mock_provider = Mock()
        mock_provider_class.return_value = mock_provider

        mock_org = Mock()
        mock_org.login = "test-org"
        mock_provider.get_organization.return_value = mock_org
        mock_repo1 = Mock()
        mock_repo1.full_name = "test-org/repo1"
        mock_repo2 = Mock()
        mock_repo2.full_name = "test-org/repo2"
        mock_repo3 = Mock()
        mock_repo3.full_name = "test-org/repo3"

        mock_repos = Mock()
        mock_repos.totalCount = 3
        mock_repos.__iter__ = Mock(
            return_value=iter([mock_repo1, mock_repo2, mock_repo3])
        )
        mock_org.get_repos.return_value = mock_repos

        main()

        mock_provider_class.assert_called_once()
        mock_provider.get_organization.assert_called_once()

        assert mock_provider.update_readme_in_repo.call_count == 3
        mock_provider.update_readme_in_repo.assert_any_call(
            mock_repo1, README_CONTENT, BRANCH_NAME
        )
        mock_provider.update_readme_in_repo.assert_any_call(
            mock_repo2, README_CONTENT, BRANCH_NAME
        )
        mock_provider.update_readme_in_repo.assert_any_call(
            mock_repo3, README_CONTENT, BRANCH_NAME
        )

        captured = capsys.readouterr()
        assert "Connecting to GitHub..." in captured.out
        assert "Connected to organization: test-org" in captured.out
        assert "Found 3 repositories" in captured.out
        assert "Successfully processed: 3" in captured.out

    @patch("main.GithubProvider")
    def test_main_handles_empty_repos(
        self, mock_provider_class: "MagicMock", capsys: "Any"
    ) -> "None":
        mock_provider = Mock()
        mock_provider_class.return_value = mock_provider

        mock_org = Mock()
        mock_org.login = "empty-org"
        mock_provider.get_organization.return_value = mock_org

        mock_repos = Mock()
        mock_repos.totalCount = 0
        mock_repos.__iter__ = Mock(return_value=iter([]))
        mock_org.get_repos.return_value = mock_repos

        main()

        mock_provider.update_readme_in_repo.assert_not_called()

        captured = capsys.readouterr()
        assert "Found 0 repositories" in captured.out
        assert "Successfully processed: 0" in captured.out
