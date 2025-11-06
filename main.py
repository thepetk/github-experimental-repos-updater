#!/usr/bin/env python3

import os
import sys
from github.Repository import Repository
from github.Organization import Organization
from github import Github, GithubException


# GITHUB_TOKEN: The token used to perform all the updates action
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

if not GITHUB_TOKEN:
    print("Error: GITHUB_TOKEN environment variable is not set")
    sys.exit(1)

# GITHUB_ORG: The org used to perform all the updates action
GITHUB_ORG = os.getenv("GITHUB_ORG")

if not GITHUB_ORG:
    print("Error: GITHUB_ORG environment variable is not set")
    sys.exit(1)

# README_CONTENT: The content to add to README.md files
README_CONTENT = """> [!IMPORTANT]
> This is an experimental repo used only for testing"""

# BRANCH_NAME: The branch name to use for the updates
BRANCH_NAME = "automatic-update-readme"


class GithubProvider:
    """
    GitHub Provider to interact with GitHub API.
    """

    def __init__(self, token=GITHUB_TOKEN) -> "None":
        self.cl = Github(token)

    def get_organization(self, org_name: str = GITHUB_ORG) -> "Organization":  # type: ignore
        return self.cl.get_organization(org_name)

    def get_default_branch(self, repo: "Repository") -> "str":
        return repo.default_branch

    def update_readme_in_repo(
        self, repo: "Repository", readme_content: "str", branch_name: "str"
    ) -> "bool":
        """
        updates or creates README.md in a given repository
        """
        readme_path = "README.md"

        print(f"Processing repository: {repo.full_name}")
        default_branch = self.get_default_branch(repo)
        print(f"  Default branch: {default_branch}")

        ref = repo.get_git_ref(f"heads/{default_branch}")
        default_sha = ref.object.sha

        try:
            existing_branch = repo.get_git_ref(f"heads/{branch_name}")
            print(f"  Branch '{branch_name}' already exists, deleting it first")
            existing_branch.delete()
        except GithubException:
            # branch exits - pass
            pass

        repo.create_git_ref(ref=f"refs/heads/{branch_name}", sha=default_sha)
        print(f"  Created branch: {branch_name}")

        try:
            readme_file = repo.get_contents(readme_path, ref=branch_name)

            if isinstance(readme_file, list):
                readme_file = readme_file[0]

            existing_content = readme_file.decoded_content.decode("utf-8")

            if "[!IMPORTANT]" in existing_content:
                # already there
                return False

            updated_content = f"{readme_content}\n\n{existing_content}"

            repo.update_file(
                path=readme_path,
                message="chore: update README with important notice",
                content=updated_content,
                sha=readme_file.sha,
                branch=branch_name,
            )
            print("  Updated existing README.md")
        except GithubException as e:
            if e.status == 404:
                # README doesn't exist, create it
                repo.create_file(
                    path=readme_path,
                    message="chore: add README with important notice",
                    content=readme_content,
                    branch=branch_name,
                )
                print("  Created new README.md")
            else:
                raise

        pr_title = "(chore): add readme"
        pr_body = "automatic PR to add an important notification."

        try:
            pr = repo.create_pull(
                title=pr_title, body=pr_body, head=branch_name, base=default_branch
            )
            print(f"  Created pull request: {pr.html_url}")
            return True
        except GithubException as e:
            if "A pull request already exists" in str(e):
                print(f"  Pull request already exists for branch '{branch_name}'")
                return True
            else:
                raise


def main() -> "None":
    print("Connecting to GitHub...")
    g_provider = GithubProvider()

    org = g_provider.get_organization()
    print(f"Connected to organization: {org.login}")

    repos = org.get_repos()
    repo_count = repos.totalCount
    print(f"Found {repo_count} repositories\n")

    for repo in repos:
        g_provider.update_readme_in_repo(repo, README_CONTENT, BRANCH_NAME)

    print("Summary:")
    print(f"  Successfully processed: {repo_count}")


if __name__ == "__main__":
    main()
