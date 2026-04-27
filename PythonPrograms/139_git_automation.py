import git
from git import Repo, GitCommandError, InvalidGitRepositoryError
from pathlib import Path
from datetime import datetime
from typing import Optional

class GitAutoCommitter:
    """
    Automates git add, commit, and push using GitPython.
    Handles errors for dirty repos, auth, and missing remotes.
    """

    def __init__(self, repo_path: str = "."):
        self.repo_path = Path(repo_path).resolve()
        try:
            self.repo = Repo(self.repo_path)
        except InvalidGitRepositoryError:
            raise ValueError(f"No git repository found at {self.repo_path}")

        if self.repo.bare:
            raise ValueError("Cannot work with bare repository")

    def _get_active_branch(self) -> str:
        """Return current branch name with detached HEAD handling."""
        try:
            return self.repo.active_branch.name
        except TypeError:
            raise RuntimeError("Repository is in detached HEAD state. Checkout a branch first.")

    def has_changes(self) -> bool:
        """Check if there are unstaged or untracked changes."""
        return self.repo.is_dirty(untracked_files=True)

    def auto_commit_push(self,
                        commit_msg: Optional[str] = None,
                        remote_name: str = "origin",
                        branch: Optional[str] = None,
                        add_all: bool = True) -> bool:
        """
        Add changes, commit, and push to remote.

        Args:
            commit_msg: Custom commit message. Defaults to timestamp.
            remote_name: Remote name to push to. Default 'origin'.
            branch: Branch to push. Defaults to current active branch.
            add_all: If True, runs 'git add -A'. If False, only adds updated files.

        Returns:
            True if push succeeded, False if no changes to commit.
        """
        if not self.has_changes():
            print("No changes detected. Nothing to commit.")
            return False

        target_branch = branch or self._get_active_branch()

        try:
            # Stage changes
            if add_all:
                self.repo.git.add(A=True)
            else:
                self.repo.git.add(u=True)

            # Commit
            if not commit_msg:
                commit_msg = f"Auto commit: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

            self.repo.index.commit(commit_msg)
            print(f"Committed to {target_branch}: {commit_msg}")

            # Push
            if remote_name not in [r.name for r in self.repo.remotes]:
                raise ValueError(f"Remote '{remote_name}' not found in repository")

            remote = self.repo.remote(name=remote_name)
            push_info = remote.push(refspec=f"{target_branch}:{target_branch}")

            for info in push_info:
                if info.flags & info.ERROR:
                    raise ConnectionError(f"Push failed: {info.summary}")
                elif info.flags & info.REJECTED:
                    raise ConnectionError(f"Push rejected: {info.summary}. Pull first.")

            print(f"Pushed to {remote_name}/{target_branch} successfully")
            return True

        except GitCommandError as e:
            if "authentication" in str(e).lower() or "permission denied" in str(e).lower():
                raise PermissionError(f"Git auth failed. Check SSH keys or credentials: {e}") from e
            elif "non-fast-forward" in str(e).lower():
                raise RuntimeError(f"Push rejected. Run 'git pull' first: {e}") from e
            else:
                raise RuntimeError(f"Git command failed: {e}") from e

    def status_summary(self) -> str:
        """Return a quick summary of repo status."""
        branch = self._get_active_branch()
        changed = len(self.repo.index.diff(None))
        untracked = len(self.repo.untracked_files)
        return f"Branch: {branch} | Unstaged changes: {changed} | Untracked files: {untracked}"

if __name__ == "__main__":
    # Example usage
    try:
        auto_git = GitAutoCommitter(".")
        print(auto_git.status_summary())

        success = auto_git.auto_commit_push(
            commit_msg="Auto update via script",
            add_all=True
        )

        if success:
            print("Auto commit and push complete.")

    except (ValueError, RuntimeError, PermissionError, ConnectionError) as e:
        print(f"Git automation error: {e}")