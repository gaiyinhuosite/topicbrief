# topicbrief

A topic briefing is usually a one-off script: one feed, one inbox, and a pile of duplicate links. Pointing that script at a new industry means rewriting how sources are gathered, how duplicates are dropped, and how the email HTML is built.

topicbrief is a small engine you configure with YAML or TOML and reuse for your own topic. It gathers documents, drops duplicates, keeps an image only when a source already provided an image URL, and writes Markdown, a self-contained HTML page, and a simple email-ready HTML file. The sample topic runs offline from synthetic fixtures. Live RSS and arXiv adapters are optional. A Grok/xAI summarizer is an optional plugin and is never required.

## Install

Requires Python 3.11 or newer. From a fresh clone:

```bash
git clone https://github.com/gaiyinhuosite/topicbrief.git
cd topicbrief
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
```

On Windows, activate with `.venv\Scripts\activate`.

Check the checkout:

```bash
ruff check .
ruff format --check .
mypy src
python -m pytest
```

`python -m pip install -e .` is enough when you only want to render a briefing. The `dev` extra adds Ruff, mypy, and pytest.

## Example

The sample config is `topics/ai-research.yaml`. Its documents are synthetic fixtures on `example.com`. They are not real articles, and the reserved `example.com` hosts do not serve images.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
topicbrief validate --config topics/ai-research.yaml
topicbrief run --config topics/ai-research.yaml
```

That writes:

- `output/ai-research.md`
- `output/ai-research.html`
- `output/ai-research.email.html`

`topicbrief validate` checks the file and does not fetch anything. `topicbrief run` prints how many documents were kept and how many duplicates were removed. Open the HTML file in a browser. Item text is copied from the fixture file. No summary is generated unless you turn on the optional plugin.

## Add a topic

Copy `topics/ai-research.yaml` to a new file. Set `topic.id` to a short lowercase slug (letters, numbers, and hyphens). That slug is the output filename. Rewrite `title` and `description` for your subject. Paths inside the file are relative to the file itself.

Use one or more sources. The first copy of a duplicate is the one that stays, so put the preferred source first.

Fixture, for offline documents you already have:

```yaml
sources:
  - id: my-fixtures
    type: fixture
    path: ../fixtures/my-topic/documents.json
```

Each JSON document needs `id`, `title`, and an absolute `http` or `https` `url`. `summary`, `authors`, `tags`, `published_at`, `image_url`, and `image_alt` are optional. `published_at` must include a timezone. `image_url`, when present, must already be an absolute `http` or `https` URL. topicbrief does not search for images and does not download them.

RSS or Atom, when you want a public feed. This adapter performs a network request only during `topicbrief run`:

```yaml
sources:
  - id: my-feed
    type: rss
    url: https://example.com/feed.xml
    max_items: 20
```

Items without a title or an absolute link are skipped. An image is attached only from `media:content`, `media:thumbnail`, or an `enclosure` whose type starts with `image/`. Other enclosures, including audio and PDF, are not treated as images.

arXiv, for a public API search. See `topics/arxiv-cs-ai.yaml`. Running that file needs a network connection. Continuous integration does not run it. The adapter reads titles, abstracts, authors, and links from the feed and does not add image URLs.

```yaml
sources:
  - id: arxiv
    type: arxiv
    query: "cat:cs.AI"
    max_results: 10
```

Dedupe strategies are `url`, `title`, and `url_or_title` (the default). URL matching ignores host case, default ports, fragments, trailing slashes, `utm_*` parameters, a short list of click identifiers, and query order. Title matching is casefolded with whitespace collapsed. Blank titles do not match each other. This is not fuzzy article matching.

`images.attach_when_present: false` drops every image URL before rendering.

`render.formats` can list `markdown`, `html`, and `email`. The HTML page is one file with embedded CSS. The email file uses a 600-pixel table and inline styles, and it does not load a remote stylesheet.

Leave the summarizer off unless you want the plugin:

```yaml
summarize:
  provider: none
```

### Optional Grok plugin

The plugin lives in `topicbrief.summarize.grok`. The core pipeline does not import it when `provider` is `none`, and it does not read an API key in that mode.

To turn it on:

```yaml
summarize:
  provider: grok
  model: grok-4.7
```

Export a key in the environment. Either name works. `XAI_API_KEY` wins when both are set. Never put the key in the topic file. `.env.example` lists the names and nothing else.

```bash
export XAI_API_KEY="your key"
topicbrief run --config topics/your-topic.yaml
```

The plugin calls the xAI Responses API at `${XAI_API_BASE:-https://api.x.ai/v1}/responses` and sends `store: false`. The default model is `grok-4.7`, which is the model id in the xAI text-generation examples. Change `model` if that id is retired. The request includes the topic title, description, and each document's id, title, URL, source summary, authors, and timestamp. It does not include image URLs, and it does not enable tools. Overview and item text from the plugin are labeled as plugin output. `topicbrief validate` still succeeds when the key is missing; `topicbrief run` fails with an error that tells you to export a key or switch the provider back to `none`.

## License

MIT. Copyright (c) 2026 gaiyinhuosite. See [LICENSE](LICENSE).

## 中文

### 问题

行业简报往往从一段一次性脚本开始：一个订阅源、一个收件箱，外加一堆重复链接。换一个行业或主题时，采集、去重和邮件 HTML 通常都要重写。

topicbrief 是一个用 YAML 或 TOML 配置的简报引擎，可以 fork 后指向你自己的主题。它收集文档、去掉重复项，只在来源已经提供图片 URL 时附上图片，并输出 Markdown、独立 HTML 页面，以及一份适合邮件的简单 HTML。示例主题使用合成 fixture，可以离线运行。RSS 和 arXiv 适配器是可选的。Grok/xAI 摘要是可选插件，不是必需项。

### 安装

需要 Python 3.11 或更高版本。全新克隆后：

```bash
git clone https://github.com/gaiyinhuosite/topicbrief.git
cd topicbrief
python -m venv .venv
source .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
mypy src
python -m pytest
```

只想生成简报时，安装命令可以换成 `python -m pip install -e .`。Windows 用 `.venv\Scripts\activate` 激活虚拟环境。

### 示例

示例配置是 `topics/ai-research.yaml`。其中的文档是放在 `example.com` 上的合成 fixture，不是真实文章。

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e .
topicbrief validate --config topics/ai-research.yaml
topicbrief run --config topics/ai-research.yaml
```

命令会写到 `output/ai-research.md`、`output/ai-research.html` 和 `output/ai-research.email.html`。条目文字来自 fixture，默认不会生成摘要。

### 添加主题

复制 `topics/ai-research.yaml`。把 `topic.id` 改成小写短标识（字母、数字、连字符），这个标识会成为输出文件名。配置里的相对路径以该配置文件所在目录为基准。去重时保留先出现的那一条，所以把优先来源写在前面。

来源类型：

- `fixture`：本地 JSON，供离线使用。每条至少要有 `id`、`title` 和绝对 `http`/`https` 的 `url`。
- `rss`：公开的 RSS 2.0 或 Atom。只有 `topicbrief run` 会发起网络请求。没有标题或绝对链接的条目会被跳过。图片只来自 `media:content`、`media:thumbnail`，或类型以 `image/` 开头的 `enclosure`。
- `arxiv`：公开的 arXiv API。示例见 `topics/arxiv-cs-ai.yaml`。运行它需要网络，持续集成不会执行这个文件。

`dedupe.strategy` 可以是 `url`、`title` 或默认的 `url_or_title`。URL 比较会忽略主机大小写、默认端口、片段、末尾斜杠、`utm_*` 参数和少量点击标识。这不是模糊匹配。

`images.attach_when_present: false` 会在渲染前丢掉所有图片 URL。程序不会去搜索图片，也不会编造图片地址。

`summarize.provider` 保持 `none` 即可离线复制来源里已有的文字。只有在需要可选插件时才改为：

```yaml
summarize:
  provider: grok
  model: grok-4.7
```

密钥放在环境变量 `XAI_API_KEY` 或 `GROK_API_KEY` 中，不要写进配置文件。两个都设置时使用 `XAI_API_KEY`。插件调用 xAI Responses API（`POST ${XAI_API_BASE:-https://api.x.ai/v1}/responses`），并发送 `store: false`。请求里有标题、链接、来源摘要、作者和时间，不包含图片 URL。

### 许可证

MIT。Copyright (c) 2026 gaiyinhuosite。详见 [LICENSE](LICENSE)。
