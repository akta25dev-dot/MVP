# Quick Push Instructions

## If Repository Already Exists:

Run this command and follow prompts:

```powershell
cd "C:\Users\mmohi\Desktop\Akta - lovable\algokit-lora-mvp"
git push -u origin main
```

When prompted:

- **Username**: `akta25dev-dot`
- **Password**: Use a **Personal Access Token** (get it from https://github.com/settings/tokens)

## If Repository Doesn't Exist Yet:

1. **Create it first**: https://github.com/new

   - Name: `MVP-BLOCKCHAIN`
   - Don't initialize with anything

2. **Then push**:

```powershell
git push -u origin main
```

## Generate Token Now (If Needed):

1. Go to: https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Name: "Local Push"
4. Check: ☑️ **repo** scope
5. Click "Generate token"
6. Copy it immediately
7. Use it as password when pushing

