<script setup lang="ts">
import { onMounted } from 'vue'
import AuthDialog from './components/AuthDialog.vue'
import { useAuthStore } from './stores/auth'

const auth = useAuthStore()

onMounted(() => auth.check())
</script>

<template>
  <div v-if="!auth.ready" class="loading">正在检查登录状态…</div>
  <AuthDialog v-else-if="!auth.user" />
  <main v-else class="app-shell">
    <header>
      <h1>实时评论墙</h1>
      <div class="user-area">
        <span class="avatar" :style="{ background: auth.user.color }">
          {{ auth.user.nickname.slice(0, 1) }}
        </span>
        <span>{{ auth.user.nickname }}</span>
        <button @click="auth.logout()">退出登录</button>
      </div>
    </header>
    <p class="subtitle">账号体系已就绪，画布功能将在后续阶段实现。</p>
  </main>
</template>

<style scoped>
.loading {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #5f5e5a;
  font-size: 14px;
}
.app-shell {
  min-height: 100vh;
  padding: 24px 32px;
}
header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
h1 {
  font-size: 22px;
  font-weight: 500;
  margin: 0;
}
.user-area {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 13px;
}
.avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  color: #fff;
}
button {
  padding: 6px 12px;
  border: 1px solid rgba(0, 0, 0, 0.16);
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
  font-size: 13px;
}
.subtitle {
  margin-top: 24px;
  color: #5f5e5a;
  font-size: 14px;
}
</style>
