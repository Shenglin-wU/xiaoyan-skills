# API key cleanup and error explanations (api-key-cleaner)

[中文](README.md) | **English**

Cleans up an AI API key a user has pasted (Gemini, OpenAI, Claude, OpenRouter). When the wrong thing was pasted, it says what was pasted and how to do it properly; when the provider refuses the key, it turns the error into one plain sentence.

## What it does

- **Cleans**: removes full-width characters, invisible characters (zero-width spaces, soft hyphens, direction marks, BOM), quotes, brackets and line breaks; a key inside a sentence (「我的金鑰：AIza…」 "my key: AIza…") is pulled out on its own.
- **Recognises the wrong thing pasted**: a Google project name (gen-lang-client-…), a project number, the masked tail shown on screen (…Ab3d), a URL, an OAuth sign-in token (ya29.…), a key's resource path (projects/…/keys/…), a variable name from sample code, another provider's key - and adds "how to do it properly".
- **Shape hints**: when the text does not look like that provider's key, it explains the right prefix and length (for example, an old-style Gemini key starts with AIza and is 39 characters long). Text with the wrong shape is still kept, because key formats can change.
- **Finds a key on the clipboard**: finds the one key in a large block of text and tells which provider it belongs to.
- **Explains refusals**: turns provider errors such as API_KEY_INVALID, ACCESS_TOKEN_TYPE_UNSUPPORTED, expired keys, a service that is not enabled, unsupported regions and usage restrictions into one sentence of Traditional Chinese a user can understand.

## Where to use it

- Desktop programs, web settings pages and chatbots where ordinary users paste their own API key.
- When a "test connection" button fails: give the user a next step that actually helps, instead of just "HTTP 400".

## Install

Python standard library only (Python 3.10 or later); nothing needs to be installed.

```
pip install -r requirements.txt   # the file is empty: there are no dependencies
```

## Quick start

```python
from api_key_cleaner import clean, explain, find_key

key, hint = clean("gemini", "我的金鑰：「AIza" + "B" * 35 + "」\n")
print(key, hint or "OK")      # AIzaBBBB… (39 characters)  OK

key, hint = clean("gemini", "gen-lang-client-0612345678")
print(hint)                   # 你貼的是 Google 的「專案名稱」，不是金鑰。…正確做法：…

print(explain("gemini", 400, '{"reason": "API_KEY_INVALID"}'))
# Google 說這把金鑰無效。最常見的原因：① 剛建立的金鑰要等 1～2 分鐘才會生效…
```

Glosses: the input 「我的金鑰：「…」」 means "my key: '…'". The second hint says "What you pasted is Google's 'project name', not a key. … How to do it properly: …". The `explain` output says "Google says this key is invalid. The most common causes: ① a newly created key takes 1-2 minutes to start working…".

Run the example: `python example.py` (all keys in it are fake).

## API

### `clean(provider, raw) -> tuple[str, str]`

- `provider`: `"gemini"`, `"openai"`, `"claude"`, `"openrouter"`.
- `raw`: the raw text the user pasted.
- Returns `(key to store, hint)`. A hint of `""` means the shape is fine; otherwise it is one sentence of explanation (when the wrong thing was pasted, it includes the first 8 characters so the user can compare; since that is not a key, no secret is leaked).
- Example: `clean("gemini", "ＡＩｚａ" + "B"*35)` → `("AIza" + "B"*35, "")`

### `find_key(text, provider="") -> tuple[str, str]`

- Finds the one key in any text, looking for the given provider first and then the others.
- Returns `(provider, key)`; returns `("", "")` when nothing is found or two or more different keys are found.
- Example: `find_key("sk-proj-" + "a"*40, "gemini")` → `("openai", "sk-proj-aaaa…")`

### `what_was_pasted(provider, text) -> str`

- When the pasted text is clearly "something else", returns one sentence saying so (for example 「你貼的是網址，不是金鑰。」 "What you pasted is a URL, not a key."); returns `""` when it may be a key.

### `explain(provider, status, detail) -> str`

- `status`: the HTTP status code (currently only recorded; the decision is based on `detail`).
- `detail`: the error text or JSON the provider returned.
- Returns one plain sentence; returns `""` when it is not a known key-related error (for example a server 500 error).

### Constants

- `HOW_TO_COPY`: for each provider, text explaining how to copy the key correctly (a dict).
- `GEMINI_KEY_PAGE`: the address of the page where a Gemini key is created (`aistudio.google.com/apikey`).

## Limits and caveats

- It only knows the key formats of four providers: Gemini, OpenAI, Claude and OpenRouter. If a format changes, `clean` still keeps the text, but the hint may be wrong.
- It does **not** contact the provider to check the key and does not store the key; store it securely yourself (for example in the operating system's keyring).
- The explanations are in Traditional Chinese and contain each provider's current key page address; they may need updating when a provider changes its site.
- Difference from the original source: one sentence that said 「小言用不了」 ("Xiaoyan can't use it") now says 「這裡用不了」 ("it can't be used here").

## Running the tests

From the repository root:

```
python -m pytest skills/api-key-cleaner
```

Or inside this folder: `python -m pytest`. All keys in the tests are fake.

## Origin and licence

This skill comes from the 小言 AI (Xiaoyan AI) project and is released under the MIT licence. The original module is `app/security/key_format.py`.
