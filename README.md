# publish-all

<!-- bmc:front -->
<p align="center"><a href="https://buymeacoffee.com/dayongfan"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&amp;emoji=&amp;slug=dayongfan&amp;button_colour=FFDD00&amp;font_colour=000000&amp;font_family=Cookie&amp;outline_colour=000000&amp;coffee_colour=ffffff" alt="Buy me a coffee"></a></p>
<!-- /bmc:front -->

One Markdown file → publish to your blog + generate platform-ready content for WeChat, Zhihu, Xiaohongshu, and more.

A [Claude Code](https://claude.ai/code) skill for content distribution across Chinese social media platforms.

## Why

You write a blog post in Markdown. Now you need it on WeChat, Zhihu, Xiaohongshu, and your blog. Each platform wants a different format. You spend 30 minutes reformatting.

`publish-all` does this in one command:

```bash
bash scripts/publish-all.sh my-post.md
```

Output:

```
~/Desktop/publish-my-post/
├── 微信订阅号-my-post.docx    # Word doc with embedded QR codes
├── 知乎-my-post.md            # Clean markdown, no QR images
├── 小红书-my-post.txt          # Short text + emojis + hashtags
└── 原文-my-post.md             # Archive
```

## Install as Claude Code Skill

```bash
# Clone
git clone https://github.com/iPythoning/publish-all.git

# Symlink to Claude Code skills
ln -s $(pwd)/publish-all ~/.claude/skills/publish-all
```

Then in Claude Code:

```
/publish-all ~/Desktop/my-article.md
/publish-all ~/Desktop/my-article.md --slug custom-slug
```

<!-- bmc:middle -->
<p align="center"><a href="https://buymeacoffee.com/dayongfan"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&amp;emoji=&amp;slug=dayongfan&amp;button_colour=FFDD00&amp;font_colour=000000&amp;font_family=Cookie&amp;outline_colour=000000&amp;coffee_colour=ffffff" alt="Buy me a coffee"></a></p>
<!-- /bmc:middle -->

## Optional: Auto-publish to blog

Create `~/.publish-all.env`:

```bash
# Option A: SSH + PostgreSQL (direct DB insert)
BLOG_SSH_HOST=user@your-server.com
BLOG_SSH_PASS=your-password
BLOG_DB_USER=dbuser
BLOG_DB_NAME=dbname
BLOG_AUTHOR_ID=auto

# Option B: REST API
BLOG_API_URL=https://yourblog.com/api/blog/publish
BLOG_API_KEY=your-api-key
```

Without this file, blog publishing is skipped — you still get all the format conversions.

## How the format conversion works

| Platform | Input | Transform | Output |
|----------|-------|-----------|--------|
| **WeChat** | Markdown | Parse headings, bold, lists, blockquotes → python-docx elements; download QR codes as inline images | `.docx` |
| **Zhihu** | Markdown | Strip QR images, convert image links to text links, add source attribution | `.md` |
| **Xiaohongshu** | Markdown | Extract key points, rewrite as short-form with emojis, add hashtags | `.txt` |

## Extending

Add a new platform in `scripts/gen-formats.py`:

```python
def generate_weibo(md: str) -> str:
    # Your conversion logic
    return weibo_text
```

Register it in `main()`, done.

## Requirements

- Python 3.10+
- `sshpass` (only if using SSH blog publishing)
- First run auto-creates a Python venv with `python-docx`, `Pillow`, `requests`

## License

MIT

## Credits

Built by [PulseAgent](https://pulseagent.io) — AI-powered B2B sales automation.

If you find this useful, check out our [B2B SDR Agent template](https://github.com/iPythoning/b2b-sdr-agent-template) (open source, one-liner deploy).

<!-- bmc:end -->
<p align="center"><a href="https://buymeacoffee.com/dayongfan"><img src="https://img.buymeacoffee.com/button-api/?text=Buy%20me%20a%20coffee&amp;emoji=&amp;slug=dayongfan&amp;button_colour=FFDD00&amp;font_colour=000000&amp;font_family=Cookie&amp;outline_colour=000000&amp;coffee_colour=ffffff" alt="Buy me a coffee"></a></p>
<!-- /bmc:end -->
