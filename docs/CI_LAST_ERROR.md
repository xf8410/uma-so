# CI 最近一次失败日志

- run: 46452227471
- sha: 7a05df6b5d6060724d97bc1a4cfe8d1a4b261b90

## 大小
```
```
## cargo error
```
```
## cargo 尾部
```
```
## patch 尾部
```
             ~~~~~~~~~^^^^^^^^
  File "/home/runner/work/uma-so/uma-so/hachimi_ura_plugin/ci_patch25.py", line 111, in _chain_26
    runpy.run_path(p, run_name="__main__")
    ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^
  File "<frozen runpy>", line 287, in run_path
  File "<frozen runpy>", line 98, in _run_module_code
  File "<frozen runpy>", line 88, in _run_code
  File "/home/runner/work/uma-so/uma-so/hachimi_ura_plugin/ci_patch26.py", line 88, in <module>
    sys.exit(main())
             ~~~~^^
  File "/home/runner/work/uma-so/uma-so/hachimi_ura_plugin/ci_patch26.py", line 83, in main
    chain_next()
    ~~~~~~~~~~^^
  File "/home/runner/work/uma-so/uma-so/hachimi_ura_plugin/ci_patch26.py", line 48, in chain_next
    runpy.run_path(str(q), run_name="__main__")
    ~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "<frozen runpy>", line 287, in run_path
  File "<frozen runpy>", line 98, in _run_module_code
  File "<frozen runpy>", line 88, in _run_code
  File "/home/runner/work/uma-so/uma-so/hachimi_ura_plugin/ci_patch36.py", line 81, in <module>
    sys.exit(main())
             ~~~~^^
  File "/home/runner/work/uma-so/uma-so/hachimi_ura_plugin/ci_patch36.py", line 63, in main
    c = s.count(a)
TypeError: count() argument 1 must be str, not tuple
```
## verify 尾部
```
```
