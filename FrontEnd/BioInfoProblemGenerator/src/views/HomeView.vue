<template>
  <div class="page">
    <header class="page-header">
      <div class="title-block">
        <h1 class="title">BioInfo Problem Generator</h1>
        <p class="subtitle">基于网络生物图像 / PDF 的智能出题与练习平台</p>
      </div>
      <el-tag type="success" effect="dark"
        >Vue 3 · Element Plus · Python Backend</el-tag
      >
    </header>

    <main class="content">
      <el-card class="glass-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <span>生成配置</span>
            <el-steps
              :active="currentStep"
              finish-status="success"
              align-center
            >
              <el-step title="导入内容" description="PDF / 图像" />
              <el-step title="题目设置" description="题型与分数" />
              <el-step title="生成练习" description="浏览与作答" />
            </el-steps>
          </div>
        </template>

        <div class="steps-container">
          <!-- Step 1: 上传 -->
          <section class="step" v-show="currentStep === 0">
            <h2 class="step-title">1. 导入 PDF 或生物图像</h2>
            <p class="step-tip">
              支持上传一份 PDF 或多张 PNG/JPG 生物学相关图片。
            </p>

            <div class="upload-grid">
              <div class="upload-column">
                <h3 class="upload-title">PDF 文档</h3>
                <el-upload
                  class="upload-area"
                  drag
                  action=""
                  :auto-upload="false"
                  :limit="1"
                  :on-change="handlePdfChange"
                  :on-remove="handlePdfRemove"
                  :file-list="pdfFileList"
                >
                  <el-icon class="upload-icon"><Document /></el-icon>
                  <div class="el-upload__text">
                    拖拽 PDF 到此处，或 <em>点击选择</em>
                  </div>
                  <template #tip>
                    <div class="el-upload__tip">
                      仅支持单个 PDF，将在后端进行解析与出题
                    </div>
                  </template>
                </el-upload>
              </div>

              <div class="upload-column">
                <h3 class="upload-title">生物学相关图片</h3>
                <el-upload
                  class="upload-area"
                  drag
                  action=""
                  :auto-upload="false"
                  multiple
                  :on-change="handleImageChange"
                  :on-remove="handleImageRemove"
                  :file-list="imageFileList"
                >
                  <el-icon class="upload-icon"><PictureFilled /></el-icon>
                  <div class="el-upload__text">
                    拖拽多张图片到此处，或 <em>点击选择</em>
                  </div>
                  <template #tip>
                    <div class="el-upload__tip">
                      建议上传清晰的知识点汇总图
                    </div>
                  </template>
                </el-upload>
              </div>
            </div>

            <el-divider />

            <div class="footer-actions">
              <el-button
                type="primary"
                @click="goToStep(1)"
                :disabled="!canProceedStep1"
              >
                下一步：题目设置
                <el-icon class="ml-1"><ArrowRight /></el-icon>
              </el-button>
            </div>
          </section>

          <!-- Step 2: 设置题目 -->
          <section class="step" v-show="currentStep === 1">
            <h2 class="step-title">2. 题目与分数设置</h2>
            <p class="step-tip">
              为每种题型独立配置数量和分数，系统会自动验证总分是否匹配。
            </p>

            <div class="question-config-table">
              <div class="table-header">
                <div class="col col-enable">启用</div>
                <div class="col col-type">题型</div>
                <div class="col col-count">题目数</div>
                <div class="col col-score">每题分数</div>
                <div class="col col-subtotal">小计分数</div>
              </div>

              <div
                class="table-row"
                v-for="(config, typeKey) in form.types"
                :key="typeKey"
              >
                <div class="col col-enable">
                  <el-checkbox v-model="config.enabled" />
                </div>
                <div class="col col-type">
                  {{ renderQuestionType(typeKey) }}
                </div>
                <div class="col col-count">
                  <el-input-number
                    v-model="config.count"
                    :min="0"
                    :max="50"
                    :disabled="!config.enabled"
                    size="small"
                  />
                </div>
                <div class="col col-score">
                  <el-input-number
                    v-model="config.score"
                    :min="0"
                    :max="20"
                    :disabled="!config.enabled"
                    size="small"
                  />
                </div>
                <div class="col col-subtotal">
                  {{ config.enabled ? config.count * config.score : 0 }}
                </div>
              </div>

              <div class="table-footer">
                <div class="footer-label">计算得到的总分：</div>
                <div
                  class="footer-value"
                  :class="{ mismatch: computedTotal !== form.totalScore }"
                >
                  {{ computedTotal }}
                </div>
                <div class="footer-label">期望总分：</div>
                <div class="footer-input">
                  <el-input-number
                    v-model="form.totalScore"
                    :min="1"
                    :max="500"
                    size="small"
                  />
                </div>
              </div>
            </div>

            <el-form
              :model="form"
              label-width="120px"
              class="config-form"
              style="margin-top: 24px"
            >
              <el-form-item label="难度（学段）">
                <el-radio-group v-model="form.difficulty">
                  <el-radio label="easy">初中</el-radio>
                  <el-radio label="medium">高中</el-radio>
                  <el-radio label="hard">大学</el-radio>
                </el-radio-group>
              </el-form-item>
            </el-form>

            <div class="footer-actions">
              <el-button @click="goToStep(0)">
                <el-icon class="mr-1"><ArrowLeft /></el-icon>
                上一步
              </el-button>
              <el-button
                type="primary"
                :loading="loading"
                @click="handleGenerate"
              >
                生成试题
                <el-icon class="ml-1"><MagicStick /></el-icon>
              </el-button>
            </div>
          </section>

          <!-- Step 3: 结果展示 -->
          <section class="step step-questions" v-show="currentStep === 2">
            <h2 class="step-title">3. 生成结果与练习</h2>

            <div v-if="result" class="result-wrapper">
              <div class="result-header">
                <el-tag v-if="result.is_bio" type="success" effect="dark"
                  >判定：生物信息相关</el-tag
                >
                <el-tag v-else type="danger" effect="dark"
                  >判定：非生物信息相关</el-tag
                >
                <span class="result-message">{{ result.message }}</span>
              </div>

              <el-alert
                v-if="!result.is_bio"
                title="检测到内容与生物信息领域不匹配，请更换 PDF / 图片或调整内容简介。"
                type="warning"
                show-icon
                class="mt-3"
              />

              <div
                v-if="
                  result.is_bio && result.questions && result.questions.length
                "
                class="questions-list"
              >
                <el-timeline>
                  <el-timeline-item
                    v-for="q in result.questions"
                    :key="q.id"
                    type="primary"
                  >
                    <el-card shadow="hover" class="question-card">
                      <div class="question-header">
                        <span class="question-type">{{
                          renderQuestionType(q.type)
                        }}</span>
                        <span class="question-meta">
                          <span v-if="q.knowledge_point" class="kp-tag">
                            {{ q.knowledge_point }}
                          </span>
                          <span class="question-score"
                            >{{ q.score ?? 0 }} 分</span
                          >
                        </span>
                      </div>
                      <p class="question-stem">{{ q.stem }}</p>

                      <ul v-if="q.options && q.options.length" class="options">
                        <li v-for="(opt, idx) in q.options" :key="idx">
                          <span class="opt-label"
                            >{{ String.fromCharCode(65 + idx) }}.</span
                          >
                          <span>{{ opt }}</span>
                        </li>
                      </ul>

                      <el-collapse>
                        <el-collapse-item title="参考答案与解析">
                          <p class="answer">答案：{{ q.answer }}</p>
                          <p v-if="q.explanation" class="explanation">
                            解析：{{ q.explanation }}
                          </p>
                        </el-collapse-item>
                      </el-collapse>
                    </el-card>
                  </el-timeline-item>
                </el-timeline>
              </div>
            </div>

            <el-empty v-else description="请先完成前两步并生成试题" />

            <div class="footer-actions">
              <el-button @click="goToStep(1)">
                <el-icon class="mr-1"><ArrowLeft /></el-icon>
                返回题目设置
              </el-button>
              <el-button @click="handleExportPdf">打印当前页面</el-button>
              <el-button @click="handleExportWord(false)">
                导出无答案 Word
              </el-button>
              <el-button type="primary" @click="handleExportWord(true)">
                导出含答案 Word
              </el-button>
            </div>
          </section>
        </div>
      </el-card>
    </main>
  </div>
</template>

<script setup>
import { ref, reactive, computed } from "vue";
import axios from "axios";
import { ElMessage } from "element-plus";
import {
  ArrowLeft,
  ArrowRight,
  Document,
  PictureFilled,
  MagicStick,
} from "@element-plus/icons-vue";

axios.defaults.baseURL = "http://127.0.0.1:5173";

const currentStep = ref(0);

const pdfFileList = ref([]);
const imageFileList = ref([]);

const form = reactive({
  totalScore: 100,
  difficulty: "medium",
  types: {
    single: { enabled: true, count: 5, score: 2 },
    multiple: { enabled: false, count: 2, score: 3 },
    judge: { enabled: false, count: 3, score: 1 },
    short: { enabled: false, count: 2, score: 5 },
  },
});

const loading = ref(false);
const result = ref(null);

const canProceedStep1 = computed(() => {
  const hasPdf = pdfFileList.value.length > 0;
  const hasImages = imageFileList.value.length > 0;
  return hasPdf || hasImages;
});

const computedTotal = computed(() => {
  let sum = 0;
  Object.values(form.types).forEach((t) => {
    if (t.enabled) sum += t.count * t.score;
  });
  return sum;
});

function goToStep(step) {
  currentStep.value = step;
}

function handlePdfChange(file, fileList) {
  pdfFileList.value = fileList.slice(-1);
}

function handlePdfRemove(file, fileList) {
  pdfFileList.value = fileList;
}

function handleImageChange(file, fileList) {
  imageFileList.value = fileList;
}

function handleImageRemove(file, fileList) {
  imageFileList.value = fileList;
}

function renderQuestionType(type) {
  switch (type) {
    case "single":
      return "单选题";
    case "multiple":
      return "多选题";
    case "judge":
      return "判断题";
    case "short":
      return "简答题";
    default:
      return "题目";
  }
}

async function handleGenerate() {
  const enabledTypes = Object.entries(form.types).filter(([_, v]) => v.enabled);

  if (!enabledTypes.length) {
    ElMessage.warning("请至少启用一种题型");
    return;
  }

  if (computedTotal.value !== form.totalScore) {
    ElMessage.error(
      `各题型分数之和（${computedTotal.value}）与期望总分（${form.totalScore}）不一致，请调整后再生成`
    );
    return;
  }

  loading.value = true;

  const formData = new FormData();

  if (pdfFileList.value[0] && pdfFileList.value[0].raw) {
    formData.append("pdf", pdfFileList.value[0].raw);
  }

  imageFileList.value.forEach((file) => {
    if (file.raw) {
      formData.append("images", file.raw);
    }
  });

  const questionTypes = enabledTypes.map(([key, v]) => ({
    type: key,
    count: v.count,
    score: v.score,
  }));

  formData.append(
    "config",
    JSON.stringify({
      description: "",
      question_types: questionTypes,
      total_score: form.totalScore,
      difficulty: form.difficulty,
    })
  );

  try {
    const { data } = await axios.post("/generate-questions", formData, {
      headers: {
        "Content-Type": "multipart/form-data",
      },
    });

    result.value = data;
    currentStep.value = 2;
  } catch (error) {
    console.error(error);
    ElMessage.error("生成失败，请检查后端服务是否已启动");
  } finally {
    loading.value = false;
  }
}

function handleExportPdf() {
  if (
    !result.value ||
    !result.value.questions ||
    !result.value.questions.length
  ) {
    ElMessage.warning("请先生成试题后再导出 PDF");
    return;
  }
  window.print();
}

async function handleExportWord(withAnswers) {
  if (
    !result.value ||
    !result.value.questions ||
    !result.value.questions.length
  ) {
    ElMessage.warning("请先生成试题后再导出 Word");
    return;
  }

  try {
    const { data } = await axios.post("/export-word", result.value, {
      params: { with_answers: withAnswers },
      responseType: "blob",
    });

    const blob = new Blob([data], {
      type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    });
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = withAnswers
      ? "bio_questions_with_answers.docx"
      : "bio_questions_without_answers.docx";
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  } catch (error) {
    console.error(error);
    ElMessage.error(
      "导出 Word 失败，请检查后端服务是否已启动并安装 python-docx"
    );
  }
}
</script>

<style scoped>
.page {
  min-height: 100vh;
  padding: 32px 40px 40px;
  box-sizing: border-box;
}

.page-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 24px;
}

.title-block {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.title {
  margin: 0;
  font-size: 28px;
  font-weight: 700;
  letter-spacing: 0.04em;
}

.subtitle {
  margin: 0;
  font-size: 14px;
  color: #9ca3af;
}

.content {
  max-width: 1120px;
  margin: 0 auto;
}

.glass-card {
  background: rgba(15, 23, 42, 0.92);
  border-radius: 16px;
  border: 1px solid rgba(148, 163, 184, 0.4);
  box-shadow: 0 24px 60px rgba(15, 23, 42, 0.8);
  backdrop-filter: blur(18px);
}

.card-header {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-header > span {
  font-weight: 600;
}

.steps-container {
  margin-top: 12px;
}

.step-title {
  margin: 0 0 8px;
  font-size: 18px;
}

.step-tip {
  margin: 0 0 20px;
  font-size: 13px;
  color: #9ca3af;
}

.upload-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 20px;
}

.upload-column {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.upload-title {
  margin: 0;
  font-size: 15px;
}

.upload-area {
  background: rgba(30, 41, 59, 0.85) !important;
  border-color: rgba(148, 163, 184, 0.3) !important;
}

.upload-area :deep(.el-upload__text) {
  color: #e5e7eb;
}

.upload-area :deep(.el-upload__tip) {
  color: #9ca3af;
}

.upload-area :deep(.el-upload-dragger) {
  background: rgba(30, 41, 59, 0.85) !important;
  border-color: rgba(148, 163, 184, 0.3) !important;
}

.upload-icon {
  font-size: 40px;
  color: #38bdf8;
  margin-bottom: 8px;
}

.config-form {
  max-width: 720px;
}

.footer-actions {
  margin-top: 24px;
  display: flex;
  justify-content: flex-end;
  gap: 12px;
}

.result-wrapper {
  margin-top: 8px;
}

.result-header {
  display: flex;
  align-items: center;
  gap: 12px;
}

.result-message {
  font-size: 14px;
  color: #d1d5db;
}

.questions-list {
  margin-top: 20px;
}

.question-card {
  background: #f7fafc;
  color: #0f172a;
  border: 1px solid #cbd5f5;
  box-shadow: 0 12px 30px rgba(15, 23, 42, 0.25);
}

.question-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 6px;
  font-size: 13px;
  color: #334155;
}

.question-type {
  font-weight: 600;
  letter-spacing: 0.04em;
}

.question-score {
  color: #1d4ed8;
}

.question-meta {
  display: flex;
  align-items: center;
  gap: 8px;
}

.kp-tag {
  padding: 2px 8px;
  border-radius: 999px;
  background: #e0f2fe;
  color: #0369a1;
  font-size: 12px;
}

.question-stem {
  margin: 4px 0 12px;
  font-size: 15px;
  line-height: 1.6;
}

.options {
  list-style: none;
  padding: 0;
  margin: 0 0 12px;
  font-size: 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.options li {
  display: flex;
  gap: 8px;
  padding: 8px 10px;
  border-radius: 8px;
  background: #e2e8f0;
  color: #0f172a;
}

.opt-label {
  color: #475569;
  font-weight: 600;
}

.answer,
.explanation {
  font-size: 14px;
  margin: 4px 0;
}

.mt-3 {
  margin-top: 12px;
}

.ml-1 {
  margin-left: 4px;
}

.mr-1 {
  margin-right: 4px;
}

.question-config-table {
  background: rgba(30, 41, 59, 0.6);
  border-radius: 12px;
  border: 1px solid rgba(148, 163, 184, 0.25);
  padding: 16px;
  margin-bottom: 20px;
}

.table-header {
  display: grid;
  grid-template-columns: 60px 1fr 100px 100px 100px;
  gap: 12px;
  padding: 12px 8px;
  background: rgba(15, 23, 42, 0.8);
  border-radius: 8px;
  font-weight: 600;
  font-size: 13px;
  color: #cbd5e1;
  margin-bottom: 8px;
}

.table-row {
  display: grid;
  grid-template-columns: 60px 1fr 100px 100px 100px;
  gap: 12px;
  padding: 12px 8px;
  align-items: center;
  border-bottom: 1px solid rgba(148, 163, 184, 0.15);
}

.table-row:last-of-type {
  border-bottom: none;
}

.col {
  display: flex;
  align-items: center;
  font-size: 14px;
}

.col-enable {
  justify-content: center;
}

.col-type {
  color: #d1d5db;
}

.col-count,
.col-score {
  justify-content: flex-start;
}

.col-subtotal {
  justify-content: flex-end;
  font-weight: 500;
  color: #38bdf8;
}

.table-footer {
  display: grid;
  grid-template-columns: auto 80px auto 150px;
  gap: 16px;
  align-items: center;
  padding: 12px 8px;
  margin-top: 12px;
  border-top: 1px solid rgba(148, 163, 184, 0.25);
}

.footer-label {
  font-size: 14px;
  color: #9ca3af;
  text-align: right;
}

.footer-value {
  font-size: 16px;
  font-weight: 600;
  color: #38bdf8;
  text-align: center;
  padding: 8px 12px;
  background: rgba(56, 189, 248, 0.1);
  border-radius: 6px;
  border: 1px solid rgba(56, 189, 248, 0.3);
}

.footer-value.mismatch {
  color: #f87171;
  background: rgba(248, 113, 113, 0.1);
  border-color: rgba(248, 113, 113, 0.3);
}

.footer-input {
  width: 100%;
}

@media print {
  .page {
    padding: 16px;
    background: #ffffff;
  }

  .page-header,
  .steps-container .step:not(.step-questions),
  .question-config-table,
  .config-form,
  .footer-actions,
  .el-alert,
  .el-empty {
    display: none !important;
  }

  .glass-card {
    background: #ffffff;
    box-shadow: none;
    border: none;
  }

  .questions-list {
    margin-top: 0;
  }
}

@media (max-width: 900px) {
  .page {
    padding: 20px 16px 24px;
  }

  .upload-grid {
    grid-template-columns: 1fr;
  }

  .page-header {
    flex-direction: column;
    align-items: flex-start;
    gap: 8px;
  }

  .table-header,
  .table-row {
    grid-template-columns: 50px 1fr 80px 80px 80px;
    gap: 8px;
  }

  .table-footer {
    grid-template-columns: auto 60px auto 120px;
    gap: 8px;
  }
}
</style>
