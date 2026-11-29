<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { ref } from 'vue'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()

const tab = ref<'login' | 'register'>('login')
const username = ref('')
const password = ref('')
const nickname = ref('')

function switchTab(next: 'login' | 'register') {
  tab.value = next
  auth.error = ''
}

async function submit() {
  const ok =
    tab.value === 'login'
      ? await auth.login(username.value, password.value)
      : await auth.register(username.value, password.value, nickname.value)

  if (ok) {
    ElMessage.success(tab.value === 'login' ? '登录成功，欢迎回来' : '注册成功，已自动登录')
  } else {
    ElMessage.error(auth.error || '操作失败，请稍后重试')
  }
}
</script>

<template>
  <div class="auth-shell">
    <section class="brand-panel">
      <div class="brand-top">
        <span class="wall-brand-mark">E</span>
        <span class="brand-name">EagleEye · 鹰眼智能</span>
      </div>
      <div class="brand-copy">
        <p class="eyebrow">REAL-TIME COMMENT WALL</p>
        <h1>让每一面墙<br />都有回声</h1>
        <p class="description">跨越地域的建议与评价，落在同一块画布上。点击、落笔、共鸣，所有变化实时可见。</p>
        <ul class="feature-list">
          <li><span class="dot dot-blue" />实时同步的画布状态</li>
          <li><span class="dot dot-green" />情绪可见的评论贴纸</li>
          <li><span class="dot dot-amber" />随时随地的团队表达</li>
        </ul>
      </div>
      <p class="brand-footer">Falconix Campus 2026 · 内部协作空间</p>
    </section>

    <section class="auth-panel">
      <div class="auth-card">
        <header class="card-header">
          <h2>{{ tab === 'login' ? '欢迎回来' : '创建账号' }}</h2>
          <p>{{ tab === 'login' ? '登录后即可参与讨论' : '加入评论墙，开始表达' }}</p>
        </header>

        <div class="segmented">
          <button :class="{ active: tab === 'login' }" @click="switchTab('login')">登录</button>
          <button :class="{ active: tab === 'register' }" @click="switchTab('register')">注册</button>
        </div>

        <form @submit.prevent="submit">
          <label class="field">
            <span>用户名</span>
            <el-input v-model="username" size="large" placeholder="请输入用户名" autocomplete="username" />
          </label>
          <label v-if="tab === 'register'" class="field">
            <span>昵称 <em>可选</em></span>
            <el-input v-model="nickname" size="large" maxlength="32" placeholder="默认与用户名相同" />
          </label>
          <label class="field">
            <span>密码</span>
            <el-input
              v-model="password"
              size="large"
              type="password"
              show-password
              placeholder="至少 6 位"
              autocomplete="current-password"
              @keyup.enter="submit"
            />
          </label>

          <el-button class="submit" type="primary" size="large" native-type="submit" :loading="false">
            {{ tab === 'login' ? '登录' : '注册并登录' }}
          </el-button>
        </form>

        <p class="switch-hint">
          {{ tab === 'login' ? '还没有账号？' : '已有账号？' }}
          <button type="button" @click="switchTab(tab === 'login' ? 'register' : 'login')">
            {{ tab === 'login' ? '立即注册' : '返回登录' }}
          </button>
        </p>
      </div>
    </section>
  </div>
</template>

<style scoped>
.auth-shell {
  min-height: 100vh;
  display: grid;
  grid-template-columns: minmax(360px, 1fr) minmax(380px, 520px);
  background: var(--wall-surface);
}
.brand-panel {
  position: relative;
  padding: 48px 64px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  color: #fff;
  background:
    radial-gradient(circle at 20% 20%, rgba(255, 255, 255, 0.16), transparent 36%),
    linear-gradient(145deg, #2049c4 0%, #2f6bff 55%, #4b86ff 100%);
  overflow: hidden;
}
.brand-panel::after {
  content: '';
  position: absolute;
  width: 420px;
  height: 420px;
  right: -120px;
  bottom: -160px;
  border-radius: 50%;
  border: 1px solid rgba(255, 255, 255, 0.22);
  box-shadow: 0 0 0 60px rgba(255, 255, 255, 0.05), 0 0 0 120px rgba(255, 255, 255, 0.04);
}
.brand-top {
  display: flex;
  align-items: center;
  gap: 12px;
  position: relative;
  z-index: 1;
}
.brand-top .wall-brand-mark {
  background: rgba(255, 255, 255, 0.18);
  box-shadow: none;
}
.brand-name {
  font-size: 14px;
  letter-spacing: 0.02em;
}
.brand-copy {
  position: relative;
  z-index: 1;
  max-width: 460px;
}
.eyebrow {
  margin: 0 0 16px;
  font-size: 11px;
  letter-spacing: 0.22em;
  color: rgba(255, 255, 255, 0.72);
}
.brand-copy h1 {
  margin: 0 0 20px;
  font-size: 44px;
  line-height: 1.25;
  font-weight: 500;
}
.description {
  margin: 0 0 28px;
  font-size: 14px;
  line-height: 1.8;
  color: rgba(255, 255, 255, 0.82);
}
.feature-list {
  list-style: none;
  margin: 0;
  padding: 0;
  display: grid;
  gap: 12px;
  font-size: 13px;
  color: rgba(255, 255, 255, 0.9);
}
.feature-list li {
  display: flex;
  align-items: center;
  gap: 10px;
}
.dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
}
.dot-blue { background: #9fc0ff; }
.dot-green { background: #8ce0b8; }
.dot-amber { background: #ffd08a; }
.brand-footer {
  position: relative;
  z-index: 1;
  margin: 0;
  font-size: 12px;
  color: rgba(255, 255, 255, 0.6);
}
.auth-panel {
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 48px;
  background: var(--wall-bg);
}
.auth-card {
  width: 100%;
  max-width: 380px;
  padding: 40px;
  border-radius: var(--wall-radius-lg);
  background: var(--wall-surface);
  box-shadow: var(--wall-shadow);
}
.card-header h2 {
  margin: 0 0 8px;
  font-size: 26px;
  font-weight: 500;
}
.card-header p {
  margin: 0 0 28px;
  font-size: 13px;
  color: var(--wall-ink-soft);
}
.segmented {
  display: flex;
  gap: 4px;
  padding: 4px;
  margin-bottom: 28px;
  border-radius: 10px;
  background: var(--wall-bg-soft);
}
.segmented button {
  flex: 1;
  padding: 9px 0;
  border: 0;
  border-radius: 8px;
  background: transparent;
  color: var(--wall-ink-soft);
  font-size: 13px;
  cursor: pointer;
}
.segmented button.active {
  background: #fff;
  color: var(--wall-ink);
  box-shadow: 0 2px 8px rgba(29, 33, 41, 0.08);
}
form {
  display: grid;
  gap: 20px;
}
.field {
  display: grid;
  gap: 8px;
  font-size: 13px;
}
.field span {
  color: var(--wall-ink);
}
.field em {
  margin-left: 4px;
  color: var(--wall-ink-soft);
  font-size: 11px;
  font-style: normal;
}
.submit {
  width: 100%;
  margin-top: 4px;
  border-radius: 10px;
  font-size: 14px;
}
.switch-hint {
  margin: 24px 0 0;
  text-align: center;
  font-size: 12px;
  color: var(--wall-ink-soft);
}
.switch-hint button {
  border: 0;
  background: transparent;
  color: var(--wall-brand);
  cursor: pointer;
  font-size: 12px;
}
@media (max-width: 900px) {
  .auth-shell { grid-template-columns: 1fr; }
  .brand-panel { display: none; }
  .auth-panel { padding: 24px; }
}
</style>
