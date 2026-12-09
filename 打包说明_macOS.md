# macOS 版打包说明

## 结论先说

**Windows 电脑无法生成 Mac 可运行的程序。** PyInstaller 不支持交叉编译，必须在一台 Mac 上执行打包。本文提供在 Mac 上打包所需的全部文件和步骤，按顺序执行即可。

---

## 一、在 Mac 上打包（约 10 分钟）

### 1. 安装 Python

打开「终端」，输入：

```bash
python3 --version
```

- 显示 3.10 以上 → 直接下一步
- 没有或版本过低 → 到 https://www.python.org/downloads/macos/ 下载安装包安装

### 2. 把项目文件夹拷到 Mac

把整个 `轩纳万象` 文件夹拷到 Mac 上，例如放到 `~/Desktop/轩纳万象`。

### 3. 安装依赖

```bash
cd ~/Desktop/轩纳万象
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install pyinstaller
```

### 4. 打包

```bash
python -m PyInstaller --noconfirm --clean build_macos.spec
```

### 5. 取产物

打包完成后，程序在：

```
dist/轩纳万象.app
```

双击即可运行。数据文件（分段表、投档线）已打包进 app 内部。

---

## 二、首次打开被系统拦怎么办

未签名的 app 会被 Gatekeeper 拦截，提示"无法打开，因为无法验证开发者"。三种处理方式：

**方式 1（推荐）**：在「访达」里右键点击 `轩纳万象.app` → 选择「打开」→ 弹窗里再点「打开」。

**方式 2**：终端执行一次，去掉隔离属性：

```bash
xattr -dr com.apple.quarantine ~/Desktop/轩纳万象/dist/轩纳万象.app
```

**方式 3**：系统设置 → 隐私与安全性 → 下方点「仍要打开」。

> 说明：这不是病毒，只是没有向苹果购买开发者证书（每年 99 美元）做签名和公证。

---

## 三、Mac 版与 Windows 版的差异

| 项目 | Windows | macOS |
|---|---|---|
| 程序形态 | 文件夹 + exe | .app 应用包 |
| 数据写入位置 | exe 同级 `data` 目录 | `~/Library/Application Support/轩纳万象/data` |
| 中文字体 | 微软雅黑 | 苹方（PingFang SC） |
| 首次运行提示 | 可能被安全软件误报 | 需右键打开 |

补录的数据（ext_info.db）在 Mac 上存放在用户目录，不在 app 包内——这是有意为之，app 包通常不可写。

---

## 四、想让别人也能直接双击（可选）

如果你希望不出现安全提示，需要：

1. 注册 Apple Developer 账号（99 美元/年）
2. 用 `codesign` 签名，再用 `notarytool` 公证

这一步对个人自用没必要，右键打开即可。

---

## 五、如果打包报错

| 报错 | 原因 | 处理 |
|---|---|---|
| `command not found: python3` | 未装 Python | 按第一节第 1 步安装 |
| `No module named PySide6` | 依赖没装 | 确认已 `source .venv/bin/activate` 再装 |
| `ModuleNotFoundError: pandas` | 同上 | `pip install -r requirements.txt` |
| 打包成功但打开闪退 | 缺数据文件 | 确认 `data/seg_2026.csv` 和 `data/admissions_2026.csv` 存在 |

排查闪退可临时改成命令行运行看日志：

```bash
cd dist/轩纳万象.app/Contents/MacOS && ./轩纳万象
```
