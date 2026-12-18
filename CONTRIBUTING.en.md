# Contributing

[中文](CONTRIBUTING.md) | **English**

Bug reports (issues) and changes (pull requests) are welcome, in English or Chinese.

## How a skill folder is laid out

```
skills/<skill-name>/
  README.md          Traditional Chinese documentation
  README.en.md       full English documentation
  requirements.txt   the packages this skill uses (empty when it needs only the standard library)
  conftest.py        empty; lets pytest import the package from this folder
  example.py         a runnable example
  <package_name>/    the Python package
  tests/             tests
```

## Rules

1. Every skill must work on its own and must not import another skill.
2. Add tests with every new feature or change. `python -m pytest skills/<skill-name>` must pass.
3. Examples and tests use made-up data only (for example 王小明, 0912-345-678, a sample shop). Never include real people's names, phone numbers, addresses or keys.
4. If you use third-party code or assets, keep the original licence notice and list it in `THIRD_PARTY_NOTICES.md`.
5. Both READMEs, Chinese (`README.md`) and English (`README.en.md`), must clearly say what the skill does, how to install it, how to use it, every function's arguments and return values, and what it cannot do.
