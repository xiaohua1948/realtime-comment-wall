<script setup lang="ts">
import { ref } from 'vue'
import { useAuthStore } from '../stores/auth'

const auth = useAuthStore()

const tab = ref<'login' | 'register'>('login')
const username = ref('')
const password = ref('')
const nickname = ref('')

async function submit() {
  if (tab.value === 'login') {
    await auth.login(username.value, password.value)
  } else {
    await auth.register(username.value, password.value, nickname.value)
  }
}
</script>

<template>
  <div class="auth-backdrop">
    <div class="auth-card">
      <h1>实时评论墙</h1>
      <p class="hint">登录后即可参与讨论</p>

      <div class="tabs">
        <button :class="{ active: tab === 'login' }" @click="tab = 'login'">登录</button>
        <button :class="{ active: tab === 'register' }" @click="tab = 'register'">注册</button>
      </div>

      <form @submit.prevent="submit">
        <label>用户名<input v-model="username" autocomplete="username" required /></label>
        <label v-if="tab === 'register'">
          昵称（可选）<input v-model="nickname" maxlength="32" />
        </label>
        <label>密码<input v-model="password" type="password" autocomplete="current-password" required /></label>

        <p v-if="auth.error" class="error">{{ auth.error }}</p>
        <button class="submit" type="submit">{{ tab === 'login' ? '登录' : '注册并登录' }}</button>
      </form>
    </div>
  </div>
</template>

<style scoped>
.auth-backdrop {
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #f7f7f5;
}
.auth-card {
  width: 360px;
  padding: 32px;
  border-radius: 16px;
  background: #fff;
  border: 1px solid rgba(0, 0, 0, 0.08);
}
h1 {
  margin: 0;
  font-size: 22px;
  font-weight: 500;
}
.hint {
  margin: 8px 0 24px;
  color: #5f5e5a;
  font-size: 13px;
}
.tabs {
  display: flex;
  gap: 8px;
  margin-bottom: 20px;
}
.tabs button {
  flex: 1;
  padding: 8px;
  border: 1px solid rgba(0, 0, 0, 0.12);
  border-radius: 8px;
  background: #fff;
  cursor: pointer;
}
.tabs button.active {
  background: #2c2c2a;
  color: #fff;
}
form {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
label {
  font-size: 13px;
  display: flex;
  flex-direction: column;
  gap: 6px;
}
input {
  padding: 10px 12px;
  border: 1px solid rgba(0, 0, 0, 0.16);
  border-radius: 8px;
  font-size: 14px;
}
.error {
  margin: 0;
  color: #a32d2d;
  font-size: 12px;
}
.submit {
  margin-top: 4px;
  padding: 10px;
  border: 0;
  border-radius: 8px;
  background: #2c2c2a;
  color: #fff;
  cursor: pointer;
}
</style>
