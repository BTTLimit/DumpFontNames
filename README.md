# DumpFontNames

查看字体文件里**完整的 name 表**，并按字体家族名把文件重命名。Windows 便携版，解压即用。

## 功能

- 打印 `name` 表**全部**平台 / 语言记录，不只当前 UI 显示的那一条
- 抬头直接给出 GDI 中英文名、Typographic 名、Full name、PostScript 名——重命名就靠这几个
- 按家族名一键重命名：中文优先，自动处理字重后缀、TTC 多家族、重名 (2)(3)
- 已安装 / 系统字体默认拒绝重命名（避免破坏注册信息）；`--dry-run` 可先预览
- `--csv` 导出（UTF-8 BOM，Excel 直接开）

## 安装

- **用现成的**：从 [Releases](https://github.com/BTTLimit/DumpFontNames/releases) 下载 `DumpFontNames-portable-v*.zip`，解压即用，不需要 Python。
- **从源码跑**：`pip install fonttools`，然后 `python DumpFontNames.py 字体.ttf`。

## 使用

- 把 `.ttf` / `.otf` / `.ttc` 拖到 `DumpFontNames.exe` 上看名字。
- 拖到 `RenameFonts.cmd` 上则按家族名重命名（中文优先）。
- 常用参数：`--face N`（TTC 第几个 face）、`--ids 1,4,6,16`（只看这几个 nameID）、`--rename` / `--dry-run` / `--rename-log`。

## 参与程度

| 环节 | 谁做的 |
| --- | --- |
| 需求、方向、验收 | 用户 |
| 代码实现、文档、调试 | AI（DeepSeek Harness 会话） |

解析、重命名、PyInstaller 打包全部由 AI 写。

> 仓库的提交作者都是账号本人——AI 没有独立账号，所以参与程度只能这样说明，`git log` 里看不出来。

<details>
<summary>详细说明（原有内容）</summary>

查看字体文件里**完整的 name 表**，并按字体家族名把文件重命名。Windows 便携版，解压即用。

做字幕 / 排版的人大概都遇到过：字体在系统里叫“微软雅黑”，在 Aegisub 里叫另一个名字，在 Word 里又是第三个。
一个 `.ttf` 里通常躺着好几十条 name 记录（不同平台、不同语言各一套），普通查看器只给你看它想让你看的那一条。这个工具把**全部**记录打出来。

## 下载

- 便携版（单文件 exe，不用装 Python）：[Releases](https://github.com/BTTLimit/DumpFontNames/releases)
- 或者直接用源码：`python DumpFontNames.py 字体.ttf`（需要 Python 3.8+ 和 `fonttools`）

## 用法

把 `.ttf` / `.otf` / `.ttc` 拖到 **DumpFontNames.exe** 上看名字；
拖到 **RenameFonts.cmd** 上则按家族名重命名。

```
DumpFontNames.exe "C:\Windows\Fonts\msyh.ttc"
DumpFontNames.exe "C:\Windows\Fonts\msyh.ttc" --face 0 --ids 1,4,6,16
DumpFontNames.exe "C:\Windows\Fonts\*.ttf" --ids 1,4,6,16 --csv names.csv
DumpFontNames.exe "C:\Downloads\*.ttf" --rename --quiet
```

## 输出示例

`DumpFontNames.exe "C:\Windows\Fonts\msyh.ttc" --face 0 --ids 1,4,6,16` 的实际输出：

```
==============================================================================
File: C:\Windows\Fonts\msyh.ttc  (19,704,352 bytes, 2 face(s))

--- face 0 ---
GDI en : Microsoft YaHei
GDI zh : 微软雅黑
Typo   : -
Full   : Microsoft YaHei
PS     : MicrosoftYaHei

ID 1   Family (GDI)     platform 3 enc 1  lang 0x0409 en-US Microsoft YaHei
ID 1   Family (GDI)     platform 3 enc 1  lang 0x0804 zh-CN 微软雅黑
ID 4   Full name        platform 3 enc 1  lang 0x0409 en-US Microsoft YaHei
ID 4   Full name        platform 3 enc 1  lang 0x0804 zh-CN 微软雅黑
ID 6   PostScript name  platform 3 enc 1  lang 0x0409 en-US MicrosoftYaHei
ID 6   PostScript name  platform 3 enc 1  lang 0x0804 zh-CN MicrosoftYaHeiRegular
```

抬头那四行就是重命名时的取名依据，下面才是按平台 / 语言铺开的全部记录。

## 关键 nameID

| ID | 含义 | 谁在用 |
| --- | --- | --- |
| 1 | GDI 家族名 | Aegisub / VSFilter —— 字幕里写的就是这个 |
| 2 | 字重 / 样式 | Subfamily，如 Bold、Light |
| 4 | 全名 | Full name |
| 6 | PostScript 名 | PS / PDF 里用 |
| 16 | 排版家族名 | Word / DirectWrite 常用 |

## 自动重命名的规则

- 优先用**中文 GDI 家族名**（ID 1，`zh-CN`）；没有中文名时依次退到英文 ID 1、ID 16、ID 4、PostScript 名。
- 非 Regular 字重会追加到文件名：`Arial` + `Bold` → `Arial Bold.ttf`；本身已带 Light 的（如等线 Light）不会重复追加。
- `.ttc` 里若有多个不同家族（例如“微软雅黑”+“Microsoft YaHei UI”），默认取第一个 face；`--rename-ttc join` 保留所有名字，`--rename-ttc skip` 跳过 `.ttc`。
- **已安装 / 系统字体默认拒绝重命名**（避免破坏注册信息）；`--force` 可强制，危险。
- 目标文件已存在时自动加 `(2)`、`(3)`。
- 先预览：`DumpFontNames.exe "字体.ttf" --rename --dry-run`
- 记录改名：`--rename-log rename-log.csv`

重命名**只改文件名**，不修改字体内容，也不安装字体；查看模式只读。

## 参数

| 参数 | 说明 |
| --- | --- |
| `--face N` | `.ttc` 里第几个 face，从 0 开始；不写 = 全部 |
| `--ids ...` | 只显示指定 nameID，例如 `1,4,6,16` |
| `--langs ...` | 只显示指定语言，例如 `0x409,0x804` |
| `--csv FILE` | 导出 CSV（UTF-8 BOM，Excel 可直接打开） |
| `--rename` | 按家族名重命名文件（中文优先） |
| `--dry-run` | 只打印计划的新名字，不实际改名 |
| `--rename-ttc` | TTC 多家族时：`first`（默认）/ `join` / `skip` |
| `--force` | 允许重命名已安装 / 系统字体（危险） |
| `--rename-log FILE` | 把 old / new 记录追加到 CSV |
| `-q`, `--quiet` | 不打印逐条记录，只显示摘要和改名结果 |

## 在脚本里调用

默认会停在 `Press Enter to close...`，批量处理时想跳过：

```bat
set DUMPFONT_NOPAUSE=1
DumpFontNames.exe "C:\Downloads\*.ttf" --rename --quiet
```

```powershell
$env:DUMPFONT_NOPAUSE = "1"
.\DumpFontNames.exe "C:\Downloads\*.ttf" --rename --quiet
```

## 构建

```bat
build.cmd
```

会装好 `fonttools` + `pyinstaller`，把 `DumpFontNames.py` 打成 `dist\DumpFontNames.exe`。
需要 Python 3.8+（发布版用 3.12 构建）。注意 `--onefile` 的单文件 exe 体积约 14 MB，这是 PyInstaller 的正常代价。

## 常见问题

**Windows 提示“未知发布者” / SmartScreen 拦截**
未签名 exe 的正常提示，点「更多信息 → 仍要运行」。从网上下载的压缩包解压后，exe 可能带“网络标记”。

**国产杀软报毒**
PyInstaller 单文件 exe 偶尔被误报。介意就用源码跑：`pip install fonttools` 然后 `python DumpFontNames.py 字体.ttf`。

**中文乱码**
在 Windows Terminal 里运行，或先 `chcp 65001`。

## 第三方组件

Python 3.12、fontTools 4.68.0、PyInstaller 6.22.3。许可证全文见 [`licenses/`](licenses/) 和 [THIRD-PARTY-NOTICES.txt](THIRD-PARTY-NOTICES.txt)。

## 许可

[MIT](LICENSE)

</details>
