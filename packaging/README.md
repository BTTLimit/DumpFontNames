# packaging —— 生成便携版 exe 的打包入口

`entry.py` 是 `PyInstaller` 的入口脚本，比直接打包 `DumpFontNames.py` 多做两件事：

1. 拖拽运行时（stdout 不是终端）把输出编码切到 UTF-8，避免中文表头乱码；
2. 程序结束后停住等回车，方便看结果；设 `DUMPFONT_NOPAUSE=1` 可跳过（脚本调用时用）。

```bat
python -m PyInstaller --onefile --console --name DumpFontNames ^
  --add-data "DumpFontNames.py;." packaging\entry.py
```

打包完的 `dist\DumpFontNames.exe` 就是 Release 里那个便携版。仓库根目录的 `build.cmd` 是直接打 `DumpFontNames.py` 的简化版，两者产物功能一致，差别只在收尾的暂停行为。
