# Git Start-of-Day Checklist

**Every team member must run these commands before starting work.**

## 1. Open the project

```powershell
cd D:\Coding\AgentCloud
```

## 2. Check your current branch and changes

```powershell
git status
git branch
```

Make sure you are on **your own feature branch**, not `main`.

Example:

```text
* Rinav
  main
```

> **Team rule:** You must always do your work on your own branch.  
> **Never develop directly on `main`.**

## 3. If you do not have a branch yet, create one

First make sure you have the latest `main`:

```powershell
git switch main
git pull
```

Then create your own branch:

```powershell
git switch -c YOUR-BRANCH-NAME
```

Example:

```powershell
git switch -c Ravi
```

Push the new branch to GitHub:

```powershell
git push -u origin YOUR-BRANCH-NAME
```

After this, future pushes only require:

```powershell
git push
```

> **Branch naming:** Use a clear name that identifies you or your feature.

---

## 4. Get the latest changes from GitHub

```powershell
git fetch origin
```

## 5. Update your own branch

```powershell
git pull
```

## 6. Bring the latest `main` into your branch

```powershell
git merge origin/main
```

If Git says:

```text
Already up to date.
```

you are ready to work.

> **Important:** You may merge `origin/main` **into your own branch** to stay updated.
>
> **You must NOT merge your branch into `main` yourself.**

## 7. Final check

```powershell
git status
```

Ideally:

```text
nothing to commit, working tree clean
```

---

# Start Working

Only after completing the checklist above should you begin making changes.

### When finished working

```powershell
git add .
git commit -m "Describe your changes"
git push
```

For a new branch, push it for the first time with:

```powershell
git push -u origin YOUR-BRANCH-NAME
```

After that, simply use:

```powershell
git push
```

---

# Pull Request and Merging Rules

### Every member must follow these rules

- **Always work on your own branch.**
- **Never commit directly to `main`.**
- **Never merge your own branch into `main`.**
- **Never merge another member's branch into `main`.**
- **Rinav and Rohan are the only members who merge code into `main`.**
- When your work is ready, **push your branch and create/update a Pull Request**.
- Wait for **Rinav or Rohan** to review and merge the Pull Request.

### Typical workflow

```mermaid
graph TD
    A[main] -->|Member creates branch| B[feature/member-branch]
    B --> C[Make changes]
    C --> D[Test & Commit]
    D --> E[Push]
    E --> F[Pull Request → main]
    F -->|Review by Rinav / Rohan| G[Merge into main]
```

---

# Important Rules

**Never start development directly on `main`.**

**Always work on your own branch.**

**Only Rinav and Rohan merge code into `main`.**

**Never use `git restore` or delete files to solve a Git error until you know whether the changes are needed.**

If `git pull` says your local changes would be overwritten:

```powershell
git stash push -m "local work"
git pull
git stash pop
```

If there is a merge conflict, stop and resolve the conflict before continuing. If the conflict involves `main` or you are unsure how to resolve it, contact **Rinav or Rohan** rather than merging into `main yourself.

---

## The 5 commands every member should remember

| Command | Purpose |
|---------|---------|
| `git status` | Check current branch and uncommitted changes |
| `git branch` | Verify which branch you are on |
| `git fetch origin` | Get latest changes from GitHub without merging |
| `git pull` | Update your own branch with remote changes |
| `git merge origin/main` | Bring the latest `main` into your branch |

**Then work.**

---

## End-of-Day Quick Check

Before finishing your work:

```powershell
git status
git add .
git commit -m "Describe your changes"
git push
```

Make sure your work is pushed to **your own branch** so it is available for review.
