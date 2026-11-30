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

  async function register(
    username: string,
    email: string,
    password: string,
    nickname?: string,
  ) {
    try {
      await authApi.register(username, email, password, nickname)
      error.value = ''
      return true
    } catch (e) {
      error.value = e instanceof Error ? e.message : '验证码发送失败'
      return false
    }
  }

  async function verifyRegister(email: string, code: string) {
    try {
      restore(await authApi.verifyRegister(email, code))
      return true
    } catch (e) {
      error.value = e instanceof Error ? e.message : '验证失败'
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

  /** 更新昵称/签名：成功后用服务端返回的用户资料覆盖本地。 */
  async function updateProfile(nickname: string, bio: string): Promise<boolean> {
    try {
      const result = await authApi.updateProfile(nickname, bio)
      user.value = result.user
      error.value = ''
      return true
    } catch (e) {
      error.value = e instanceof Error ? e.message : '保存失败'
      return false
    }
  }

  /** 上传头像：成功后用服务端返回的 avatarUrl 覆盖本地。 */
  async function uploadAvatar(file: File): Promise<boolean> {
    try {
      const result = await authApi.uploadAvatar(file)
      user.value = result.user
      error.value = ''
      return true
    } catch (e) {
      error.value = e instanceof Error ? e.message : '头像上传失败'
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

  async function check(): Promise<boolean> {
    if (!localStorage.getItem(TOKEN_KEY)) {
      ready.value = true
      return false
    }
    try {
      user.value = await authApi.me()
      return true
    } catch {
      user.value = null
      localStorage.removeItem(TOKEN_KEY)
      return false
    } finally {
      ready.value = true
    }
  }

  return {
    user, ready, error, register, verifyRegister, login, logout, check,
    updateProfile, uploadAvatar,
  }
})
