<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { onMounted } from 'vue'
import AuthDialog from './components/AuthDialog.vue'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()

onMounted(() => auth.check())

async function handleLogout() {
  await auth.logout()
  ElMessage.success('已退出登录')
}
</script>

<template>
  <div v-if="!auth.ready" class="boot-screen">
    <span class="wall-brand-mark">E</span>
    <p>正在检查登录状态…</p>
  </div>

  <AuthDialog v-else-if="!auth.user" />

  <div v-else class="workspace">
    <header class="topbar">
      <div class="brand">
        <span class="wall-brand-mark">E</span>
        <div>
          <strong>实时评论墙</strong>
          <small>EagleEye feedback wall</small>
        </div>
      </div>
      <div class="user-area">
        <span class="avatar" :style="{ background: auth.user.color }">
          {{ auth.user.nickname.slice(0, 1) }}
        </span>
        <div class="user-meta">
          <strong>{{ auth.user.nickname }}</strong>
          <small>@{{ auth.user.username }}</small>
        </div>
        <el-button size="small" plain @click="handleLogout">退出登录</el-button>
      </div>
    </header>

    <main class="workspace-body">
      <section class="welcome-card">
        <p class="eyebrow">STAGE 01 · ACCOUNT READY</p>
        <h1>你好，{{ auth.user.nickname }}</h1>
        <p class="lead">账号体系已就绪。下一阶段将在这里打开共享画布，你可以点击任意位置留下评论。</p>
        <div class="status-row">
          <span class="status-chip"><i class="dot dot-green" />登录状态正常</span>
          <span class="status-chip muted">画布功能开发中</span>
        </div>
      </section>
    </main>
  </div>
</template>

<style scoped>
.boot-screen {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 16px;
  color: var(--wall-ink-soft);
  font-size: 13px;
}
.workspace {
  min-height: 100vh;
  background: var(--wall-bg);
}
.topbar {
  height: 72px;
  padding: 0 40px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: var(--wall-surface);
  border-bottom: 1px solid var(--wall-line);
}
.brand,
.user-area {
  display: flex;
  align-items: center;
  gap: 12px;
}
.brand strong,
.user-meta strong {
  display: block;
  font-size: 14px;
  font-weight: 500;
}
.brand small,
.user-meta small {
  display: block;
  margin-top: 2px;
  font-size: 11px;
  color: var(--wall-ink-soft);
}
.avatar {
  width: 36px;
  height: 36px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
  font-size: 14px;
}
.workspace-body {
  max-width: 960px;
  margin: 0 auto;
  padding: 64px 32px;
}
.welcome-card {
  padding: 48px;
  border-radius: var(--wall-radius-lg);
  background: var(--wall-surface);
  box-shadow: var(--wall-shadow);
}
.eyebrow {
  margin: 0 0 14px;
  font-size: 11px;
  letter-spacing: 0.18em;
  color: var(--wall-brand);
}
h1 {
  margin: 0 0 14px;
  font-size: 32px;
  font-weight: 500;
}
.lead {
  margin: 0 0 28px;
  max-width: 620px;
  font-size: 14px;
  line-height: 1.8;
  color: var(--wall-ink-soft);
}
.status-row {
  display: flex;
  gap: 12px;
}
.status-chip {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  border-radius: 999px;
  background: var(--wall-brand-soft);
  color: var(--wall-brand-deep);
  font-size: 12px;
}
.status-chip.muted {
  background: var(--wall-bg-soft);
  color: var(--wall-ink-soft);
}
.dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
}
.dot-green { background: var(--wall-positive); }
@media (max-width: 640px) {
  .topbar { padding: 0 20px; }
  .workspace-body { padding: 32px 20px; }
  .welcome-card { padding: 32px 24px; }
}
</style>
