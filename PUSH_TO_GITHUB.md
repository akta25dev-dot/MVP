# Pushing to New GitHub Account

## Step 1: Create New Repository on GitHub

1. Go to your new GitHub account
2. Click the **+** icon → **New repository**
3. Repository name: `algokit-lora-mvp` (or any name you want)
4. Description: "Supply Redistribution System - Algorand Blockchain Integration"
5. Choose **Private** or **Public**
6. **DO NOT** initialize with README, .gitignore, or license (we already have these)
7. Click **Create repository**

## Step 2: Update Remote URL

After creating the repo, GitHub will show you the URL. It will look like:

- `https://github.com/YOUR_USERNAME/algokit-lora-mvp.git`

Update the remote:

```powershell
cd "C:\Users\mmohi\Desktop\Akta - lovable\algokit-lora-mvp"
git remote set-url origin https://github.com/YOUR_USERNAME/algokit-lora-mvp.git
```

Or if you want to add it as a new remote:

```powershell
git remote remove origin
git remote add origin https://github.com/YOUR_USERNAME/algokit-lora-mvp.git
```

## Step 3: Stage and Commit Files

```powershell
# Stage all files (except those in .gitignore)
git add .

# Check what will be committed (make sure .env.local is NOT listed)
git status

# Commit
git commit -m "Initial commit: Algorand Supply Redistribution MVP"
```

## Step 4: Create and Push to Branch

```powershell
# Create a new branch (if you want)
git checkout -b main

# Or push to existing main branch
git push -u origin main
```

## Step 5: Verify

- Check GitHub: Your repo should show all files
- Verify `.env.local` is NOT visible (it's gitignored for security)

