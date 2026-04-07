#!/bin/bash
# ──────────────────────────────────────────────────────────
# publish-all: One markdown → All platforms
# ──────────────────────────────────────────────────────────
# Usage:
#   ./scripts/publish-all.sh <file.md> [slug] [lang]
#
# Examples:
#   ./scripts/publish-all.sh ~/Desktop/blog.md
#   ./scripts/publish-all.sh ~/Desktop/blog.md my-custom-slug
#   ./scripts/publish-all.sh ~/Desktop/blog.md my-custom-slug zh,en
#
# Output:
#   ~/Desktop/publish-{slug}/
#     ├── 微信订阅号-{slug}.docx
#     ├── 知乎-{slug}.md
#     ├── 小红书-{slug}.txt
#     └── 原文-{slug}.md
#
# Config (optional, for blog publishing):
#   ~/.publish-all.env
# ──────────────────────────────────────────────────────────
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
PYTHON="$VENV_DIR/bin/python"
ENV_FILE="${PUBLISH_ALL_ENV:-$HOME/.publish-all.env}"

# ── Colors ──
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; BLUE='\033[0;34m'; NC='\033[0m'

# ── Args ──
FILE="${1:?Usage: publish-all.sh <file.md> [slug] [lang]}"
CUSTOM_SLUG="${2:-}"
LANGS="${3:-zh}"

if [ ! -f "$FILE" ]; then
  echo -e "${RED}File not found: $FILE${NC}"; exit 1
fi

# ── Load config ──
BLOG_SSH_HOST="" BLOG_SSH_PASS="" BLOG_DB_USER="" BLOG_DB_NAME="" BLOG_AUTHOR_ID=""
BLOG_API_URL="" BLOG_API_KEY=""

if [ -f "$ENV_FILE" ]; then
  # shellcheck source=/dev/null
  source "$ENV_FILE"
  echo -e "${GREEN}Loaded config from $ENV_FILE${NC}"
fi

# ── Extract metadata ──
TITLE=$(grep -m1 '^# ' "$FILE" | sed 's/^# //')
[ -z "$TITLE" ] && { echo -e "${RED}No # heading found${NC}"; exit 1; }

if [ -n "$CUSTOM_SLUG" ]; then
  SLUG="$CUSTOM_SLUG"
else
  SLUG=$(echo "$TITLE" | sed 's/[^a-zA-Z0-9 ]/ /g' | tr '[:upper:]' '[:lower:]' | sed 's/  */ /g;s/^ //;s/ $//' | tr ' ' '-' | sed 's/--*/-/g')
  [ -z "$SLUG" ] || [ "$SLUG" = "-" ] && SLUG="post-$(date +%Y%m%d-%H%M%S)"
fi

DESCRIPTION=$(awk '/^# /{found=1; next} found && /^$/{next} found && !/^---/{gsub(/[>*_\[\]`]/, ""); print; exit}' "$FILE")
OUTPUT_DIR="$HOME/Desktop/publish-${SLUG}"
mkdir -p "$OUTPUT_DIR"

echo ""
echo -e "${BLUE}═══════════════════════════════════════${NC}"
echo -e "${BLUE}  publish-all${NC}"
echo -e "${BLUE}═══════════════════════════════════════${NC}"
echo -e "Title:  ${YELLOW}${TITLE}${NC}"
echo -e "Slug:   ${SLUG}"
echo -e "Langs:  ${LANGS}"
echo -e "Output: ${OUTPUT_DIR}"
echo ""

# ──────────────────────────────────────────────
# Step 1: Publish to blog (if configured)
# ──────────────────────────────────────────────

do_ssh() {
  sshpass -p "$BLOG_SSH_PASS" ssh -o StrictHostKeyChecking=no -o PubkeyAuthentication=no "$BLOG_SSH_HOST" "$@"
}
do_scp() {
  sshpass -p "$BLOG_SSH_PASS" scp -o StrictHostKeyChecking=no -o PubkeyAuthentication=no "$@"
}

publish_blog_ssh() {
  echo -e "${BLUE}[Blog] Publishing via SSH...${NC}"

  # Get author ID
  set +e
  if [ "$BLOG_AUTHOR_ID" = "auto" ] || [ -z "$BLOG_AUTHOR_ID" ]; then
    BLOG_AUTHOR_ID=$(do_ssh "docker exec portal-postgres psql -U $BLOG_DB_USER -d $BLOG_DB_NAME -t -c \"SELECT id FROM \\\"user\\\" WHERE role='admin' LIMIT 1;\"" 2>/dev/null | grep -oE '[0-9a-f-]{36}')
  fi
  set -e

  [ -z "$BLOG_AUTHOR_ID" ] && { echo -e "${RED}  No admin user found${NC}"; return 1; }

  CONTENT=$(awk '/^# /{found=1; next} found{print}' "$FILE")
  [ -z "$CONTENT" ] && CONTENT=$(cat "$FILE")

  IFS=',' read -ra LANG_ARRAY <<< "$LANGS"
  for lang in "${LANG_ARRAY[@]}"; do
    lang=$(echo "$lang" | tr -d ' ')
    SQL_FILE=$(mktemp)
    cat > "$SQL_FILE" << SQLEOF
INSERT INTO posts (id, language, post_type, author_id, title, slug, content, description, status, visibility, published_at, created_at, updated_at)
VALUES (
  gen_random_uuid(), '${lang}', 'blog', '${BLOG_AUTHOR_ID}',
  \$T\$${TITLE}\$T\$, '${SLUG}', \$C\$${CONTENT}\$C\$, \$D\$${DESCRIPTION}\$D\$,
  'published', 'public', NOW(), NOW(), NOW()
)
ON CONFLICT (language, slug, post_type) DO UPDATE SET
  title = EXCLUDED.title, content = EXCLUDED.content,
  description = EXCLUDED.description, updated_at = NOW();
SQLEOF
    set +e
    do_scp "$SQL_FILE" "${BLOG_SSH_HOST}:/tmp/blog-insert.sql" 2>/dev/null
    RESULT=$(do_ssh "docker exec -i portal-postgres psql -U $BLOG_DB_USER -d $BLOG_DB_NAME < /tmp/blog-insert.sql" 2>/dev/null)
    set -e
    rm -f "$SQL_FILE"
    echo -e "  ${GREEN}[$lang] published${NC}"
  done
}

publish_blog_api() {
  echo -e "${BLUE}[Blog] Publishing via API...${NC}"
  CONTENT=$(cat "$FILE")

  IFS=',' read -ra LANG_ARRAY <<< "$LANGS"
  for lang in "${LANG_ARRAY[@]}"; do
    lang=$(echo "$lang" | tr -d ' ')
    PAYLOAD=$(python3 -c "
import json, sys
print(json.dumps({
    'title': '''$TITLE''',
    'slug': '$SLUG',
    'content': sys.stdin.read(),
    'description': '''$DESCRIPTION''',
    'language': '$lang',
    'status': 'published'
}, ensure_ascii=False))
" < "$FILE")

    RESPONSE=$(curl -s -X POST "$BLOG_API_URL" \
      -H "Authorization: Bearer $BLOG_API_KEY" \
      -H "Content-Type: application/json" \
      -d "$PAYLOAD")
    echo -e "  ${GREEN}[$lang] $RESPONSE${NC}"
  done
}

if [ -n "$BLOG_SSH_HOST" ] && [ -n "$BLOG_SSH_PASS" ]; then
  publish_blog_ssh
elif [ -n "$BLOG_API_URL" ] && [ -n "$BLOG_API_KEY" ]; then
  publish_blog_api
else
  echo -e "${YELLOW}[Blog] Skipped (no config in $ENV_FILE)${NC}"
fi

# ──────────────────────────────────────────────
# Step 2: Generate platform formats
# ──────────────────────────────────────────────

if [ ! -f "$PYTHON" ]; then
  echo -e "${YELLOW}Setting up Python env (first run only)...${NC}"
  python3 -m venv "$VENV_DIR"
  "$VENV_DIR/bin/pip" install -q python-docx Pillow requests
fi

echo ""
echo -e "${BLUE}[Formats] Generating...${NC}"
"$PYTHON" "$SCRIPT_DIR/gen-formats.py" "$FILE" "$OUTPUT_DIR" --slug "$SLUG"

# ──────────────────────────────────────────────
# Summary
# ──────────────────────────────────────────────
echo ""
echo -e "${GREEN}═══════════════════════════════════════${NC}"
echo -e "${GREEN}  Done! Output: $OUTPUT_DIR${NC}"
echo -e "${GREEN}═══════════════════════════════════════${NC}"
echo ""
ls -1 "$OUTPUT_DIR" | sed 's/^/  /'
echo ""
echo "Next steps:"
echo "  WeChat  → import the .docx file"
echo "  Zhihu   → paste the .md into editor"
echo "  XHS     → copy the .txt and post"
