# Environment Variables Setup

## Where to Put .env File

The `.env` file should be placed in the **project root** (same directory as `docker-compose.yml`), not in the `langgraph/` directory.

```
changedetection.io/
├── docker-compose.yml
├── .env                    ← Put it here!
├── langgraph/
│   ├── app.py
│   ├── workflow.py
│   └── ...
└── ...
```

## Why Project Root?

Docker Compose automatically reads `.env` files from the same directory where `docker-compose.yml` is located. The environment variables are then passed to containers using the `${VARIABLE_NAME:-}` syntax.

## Setup Steps

1. **Copy the example file:**
   ```bash
   cd /path/to/changedetection.io
   cp .env.example .env
   ```

2. **Edit `.env` and add your keys:**
   ```bash
   nano .env
   # or
   vim .env
   ```

3. **Add your API keys:**
   ```env
   OPENAI_API_KEY=sk-your-actual-key-here
   CHANGEDETECTION_API_KEY=your-changedetection-key-here
   ```

4. **Restart Docker Compose:**
   ```bash
   docker-compose down
   docker-compose up -d
   ```

## Getting API Keys

### OpenAI API Key

1. Go to https://platform.openai.com/api-keys
2. Sign in or create an account
3. Click "Create new secret key"
4. Copy the key (starts with `sk-`)
5. Add to `.env` file

**Note**: If you don't set this, the workflow will use mock refactoring (no LLM calls, but still demonstrates the flow).

### changedetection.io API Key

1. Start changedetection.io:
   ```bash
   docker-compose up -d changedetection
   ```

2. Open http://localhost:5000

3. Go to **Settings** > **API**

4. Click the API key to copy it

5. Add to `.env` file

**Note**: This is optional if changedetection.io is running without authentication.

## Verification

Check if environment variables are loaded:

```bash
# Check from host
docker-compose exec langgraph env | grep OPENAI_API_KEY

# Or check in the UI
# Open http://localhost:8501
# Check sidebar for API key status
```

## Security Notes

- ✅ `.env` is already in `.gitignore` (won't be committed)
- ✅ Never commit `.env` files to version control
- ✅ Use `.env.example` as a template (without real keys)
- ✅ Rotate API keys if they're accidentally exposed

## Troubleshooting

### Variables Not Loading

1. **Check file location:**
   ```bash
   # Should be in project root
   ls -la .env
   # Should show: .env in same dir as docker-compose.yml
   ```

2. **Check file format:**
   ```bash
   # No spaces around =
   OPENAI_API_KEY=sk-xxx  # ✅ Correct
   OPENAI_API_KEY = sk-xxx  # ❌ Wrong (spaces)
   ```

3. **Restart containers:**
   ```bash
   docker-compose down
   docker-compose up -d
   ```

4. **Check logs:**
   ```bash
   docker-compose logs langgraph | grep -i "api key"
   ```

### Alternative: Set in docker-compose.yml

If `.env` doesn't work, you can set variables directly in `docker-compose.yml`:

```yaml
environment:
  - OPENAI_API_KEY=sk-your-key-here
  - CHANGEDETECTION_API_KEY=your-key-here
```

**Note**: This is less secure as the keys will be visible in the file.

