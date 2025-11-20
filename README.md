# BioInfo Problem Generator / 生物信息试题自动生成平台

## 1. 项目简介

本项目（BioInfo Problem Generator）是一个基于 PDF 文档和生物学相关图片的智能出题与练习平台，用于自动生成生物 / 生物信息学方向的试题，并支持在线浏览、练习和导出 Word 文档。

系统由 **Vue 3 + Element Plus 前端** 和 **FastAPI 后端** 组成。后端可以调用阿里云通义千问模型（DashScope），在没有配置 API Key 的情况下，会自动回退到基于关键词和内置模板的本地出题逻辑，保证系统在无大模型服务时也能正常工作。

---

## 2. 功能特性

- **上传 PDF 与图像**  
  支持上传一份 PDF 文档或多张 PNG/JPG 生物学相关图片，作为出题材料。

- **灵活的题目配置**  
  在前端界面中为不同题型（单选、多选、判断、简答）配置题目数量、每题分数和期望总分，系统会自动校验总分是否一致。

- **多难度支持**  
  支持 `easy`（初中）、`medium`（高中）、`hard`（大学/竞赛）三个难度等级，对应不同学段的命题风格。

- **生物领域相关性判定**  
  后端会根据上传内容判断其是否属于生物 / 生物信息学领域，并在前端界面中给出「生物信息相关 / 非生物信息相关」提示，避免对无关材料出题。

- **基于大模型的试题生成**  
  在配置了 DashScope API Key 的情况下，后端会调用通义千问模型对材料进行摘要，并按照题型配置生成正式考试风格的试题和解析。


- **导出 Word 文档**  
  支持一键导出含答案或不含答案的 `.docx` 试卷文件，方便打印或下发给学生。

---

## 3. 技术栈

- **前端**

  - Vue 3
  - Vite
  - Element Plus & @element-plus/icons-vue
  - Pinia
  - Vue Router

- **后端**

  - Python 3
  - FastAPI
  - Pydantic
  - Requests
  - PyPDF2（PDF 文本解析，可选）
  - python-docx（Word 导出，用于 `/export-word` 接口）

- **大模型服务（可选）**

  - 阿里云 DashScope（通义千问系列模型，如 `qwen-plus`、`qwen-vl-plus`）

---

## 4. 项目结构

```text
.
├─ BackEnd/
│  └─ bioinfo_problem_backend/
│     └─ main.py           # FastAPI 后端入口
└─ FrontEnd/
   └─ BioInfoProblemGenerator/
      ├─ src/              # Vue 3 前端源码
      ├─ package.json
      └─ README.md         # Vite/Vue 项目自带说明
```

根目录下本文件 `README.md` 作为整个前后端项目的总说明；前端目录中的 `README.md` 是 Vite 模板说明，可按需要保留或替换。

---

## 5. 后端环境配置

### 5.1 环境要求

- Python 3.10+（推荐）
- pip

### 5.2 安装依赖

1. 打开终端，进入后端目录：

   ```bash
   cd BackEnd/bioinfo_problem_backend
   ```

2. （可选但推荐）创建并激活虚拟环境：

   ```bash
   python -m venv .venv
   .venv\Scripts\activate  # Windows
   ```

3. 安装 Python 依赖：

   ```bash
   pip install fastapi "uvicorn[standard]" requests PyPDF2 python-docx python-multipart
   ```

> 说明：`python-docx` 用于 Word 导出接口 `/export-word`；`python-multipart` 用于处理文件上传。

### 5.3 配置通义千问 DashScope API Key（可选）

在 `BackEnd/bioinfo_problem_backend/main.py` 中可以看到如下配置：

```python
TONGYI_API_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
DASHSCOPE_API_KEY = ""  # 填入通义千问大模型API Key
```

将 `DASHSCOPE_API_KEY` 设置为你的 DashScope API Key，例如：

```python
DASHSCOPE_API_KEY = "YOUR_DASHSCOPE_API_KEY"
```

- 如果 **未配置** API Key，后端将：
  - 在日志中输出警告：`DASHSCOPE_API_KEY is not set; LLM calls will fall back to keyword rules.`
  - 使用关键词规则和内置题库模板进行分类与出题。
- 如果 **已配置** API Key，后端将：
  - 使用 `qwen-plus`、`qwen-vl-plus` 等模型对材料做摘要，并自动生成试题。

### 5.4 启动后端服务

在 `BackEnd/bioinfo_problem_backend` 目录下执行：

```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

- 根路径 `/` 会返回 `{"status": "ok"}`，可用于健康检查。
- CORS 已配置允许 `http://localhost:5173` 和 `http://127.0.0.1:5173` 访问，前端开发服务器可直接调用后端接口。

---

## 6. 前端环境配置

### 6.1 环境要求

- Node.js `^20.19.0` 或 `>=22.12.0`（见 `FrontEnd/BioInfoProblemGenerator/package.json`）
- npm 或 pnpm（说明以 npm 为例）

### 6.2 安装依赖

```bash
cd FrontEnd/BioInfoProblemGenerator
npm install
```

### 6.3 启动前端开发服务器

```bash
npm run dev
```

在浏览器中访问终端输出的地址（通常为 `http://localhost:5173`）。

前端已在 `HomeView.vue` 中配置：

- `axios.defaults.baseURL = "http://127.0.0.1:8000"`  
  请确保后端服务在该地址和端口上运行。

---

## 7. 使用说明

1. **步骤一：导入内容**

   - 上传一份 PDF，或上传多张生物学相关的 PNG/JPG 图片。
   - 在配置了 API Key 时，后端会尝试解析 PDF 文本，并对图片进行简要描述，用于后续出题。

2. **步骤二：配置题目**

   - 在「题目与分数设置」区域勾选需要启用的题型：`single`（单选）、`multiple`（多选）、`judge`（判断）、`short`（简答）。
   - 为每种题型设置题目数量和每题分数。
   - 设置期望总分，界面会实时计算各题型小计并检查是否与期望总分一致。

3. **步骤三：生成与练习**

   - 点击「生成试题」按钮，前端会将上传的文件和配置一并提交到后端 `/generate-questions` 接口。
   - 如果内容被判定为非生物 / 非生物信息领域，界面会给出警告，不生成试题。
   - 如果内容被判定为生物相关，界面会以时间轴的形式展示每一道题目，包括题型、分值、知识点标签、题干、选项以及答案解析。

4. **导出功能**

   - **打印当前页面**：使用浏览器的打印功能，将当前练习界面导出为 PDF。
   - **导出 Word**：
     - 「导出无答案 Word」：仅包含题目。
     - 「导出含答案 Word」：包含题目、标准答案和解析。
   - 注意：导出 Word 依赖后端安装 `python-docx`，否则 `/export-word` 接口会返回 500 错误并提示安装。

---

## 8. 后端接口概览

- `GET /`

  - 功能：健康检查，返回 `{"status": "ok"}`。

- `POST /generate-questions`

  - 请求方式：`multipart/form-data`
  - 字段：
    - `pdf`：可选，单个 PDF 文件。
    - `images`：可选，多张图片文件。
    - `config`：字符串形式的 JSON，主要字段包括：
      - `description`：字符串，可选，对材料的补充文字描述。
      - `question_types`：形如 `{ type, count, score }` 的列表。
      - `total_score`：期望总分。
      - `difficulty`：`"easy" | "medium" | "hard"`。
  - 返回数据：`GenerateResponse`，包含：
    - `is_bio`：布尔值，是否判定为生物相关内容。
    - `message`：判定说明与提示信息。
    - `questions`：由 `Question` 组成的题目列表。

- `POST /export-word`

  - 请求体：JSON，与 `GenerateResponse` 结构相同，一般直接传前端当前的生成结果。
  - 查询参数：`with_answers: bool`，是否在导出的 Word 中包含答案与解析。
  - 返回值：`.docx` 文件流。

---

## 9. 注意事项与后续改进

- 当前系统主要面向生物 / 生物信息学内容，对于非生物材料会给出明确提示并不生成试题。
- 对于纯图片或扫描版 PDF，后端暂未集成 OCR，文本抽取效果依赖于 PDF 是否包含可解析文本层。
- 可以在此基础上扩展更多功能，例如：
  - 增加用户登录与历史试卷管理；
  - 将生成的题目持久化到数据库；
  - 对接教学管理系统（LMS）或在线作业平台。

---

## 10. 许可证说明

本项目目前主要用于课程作业、科研或个人学习，如需对外正式开源或商用，请在此处补充合适的开源许可证（如 MIT、Apache-2.0 等）并在代码仓库中同步更新相关说明。
