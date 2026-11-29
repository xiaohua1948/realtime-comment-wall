import { defineStore } from 'pinia'
import { ref } from 'vue'
import * as authApi from '../api/auth'
import type { User } from '../api/auth'

const TOKEN_KEY = 'wall-token'

export const useAuthStore = defineStore('auth', () => {
  const user = ref<User | null>(null)
  const ready = ref(false)
  const error = ref('')

  function restore(result: authApi.AuthResult) {
    user.value = result.user
    localStorage.setItem(TOKEN_KEY, result.token)
    error.value = ''
  }

  async function register(username: string, password: string, nickname?: string) {
    try {
      restore(await authApi.register(username, password, nickname))
      return true
    } catch (e) {
      error.value = e instanceof Error ? e.message : '注册失败'
      return false
    }
  }

  async function login(username: string, password: string) {
    try {
      restore(await authApi.login(username, password))
      return true
    } catch (e) {
      error.value = e instanceof Error ? e.message : '登录失败'
      return false
    }
  }

  async function logout() {
    try {
      await authApi.logout()
    } finally {
      user.value = null
      localStorage.removeItem(TOKEN_KEY)
    }
  }

  async function check() {
    if (!localStorage.getItem(TOKEN_KEY)) {
      ready.value = true
      return
    }
    try {
      user.value = await authApi.me()
    } catch {
      user.value = null
      localStorage.removeItem(TOKEN_KEY)
    } finally {
      ready.value = true
    }
  }

  return { user, ready, error, register, login, logout, check }
})
