<script setup lang="ts">
import { ElMessage } from 'element-plus'
import { ref, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import Avatar from './Avatar.vue'

const props = defineProps<{ modelValue: boolean }>()
const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'logout'): void
}>()

const auth = useAuthStore()
const nickname = ref('')
const bio = ref('')
const uploading = ref(false)
const saving = ref(false)

// 打开时用当前用户资料初始化表单
watch(
  () => props.modelValue,
  (open) => {
    if (open && auth.user) {
      nickname.value = auth.user.nickname
      bio.value = auth.user.bio || ''
    }
  },
)

function close() {
  emit('update:modelValue', false)
}

async function save() {
  const name = nickname.value.trim()
  if (!name || name.length > 20) {
    ElMessage.error('昵称须为 1-20 个字符')
    return
  }
  saving.value = true
  const ok = await auth.updateProfile(name, bio.value.trim())
  saving.value = false
  if (ok) {
    ElMessage.success('资料已保存')
    close()
  } else {
    ElMessage.error(auth.error || '保存失败')
  }
}

async function onAvatarChange(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  input.value = '' // 允许重复选择同一文件
  if (!file) return
  const allowed = ['image/jpeg', 'image/png', 'image/webp']
  if (!allowed.includes(file.type)) {
    ElMessage.error('仅支持 JPG/PNG/WebP 图片')
    return
  }
  if (file.size > 2 * 1024 * 1024) {
    ElMessage.error('头像不能超过 2MB')
    return
  }
  uploading.value = true
  const ok = await auth.uploadAvatar(file)
  uploading.value = false
  if (ok) {
    ElMessage.success('头像已更新')
  } else {
    ElMessage.error(auth.error || '头像上传失败')
  }
}
</script>

<template>
  <el-dialog
    :model-value="modelValue"
    title="完善个人资料"
    width="420px"
    align-center
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div v-if="auth.user" class="profile-form">
      <div class="avatar-row">
        <Avatar :user="auth.user" :size="56" />
        <label class="upload-btn">
          <el-button size="small" :loading="uploading" tag="span">上传头像</el-button>
          <input
            type="file"
            accept=".jpg,.jpeg,.png,.webp"
            :disabled="uploading"
            @change="onAvatarChange"
          />
        </label>
        <span class="avatar-hint">JPG / PNG / WebP，≤ 2MB</span>
      </div>

      <div class="field">
        <label>昵称</label>
        <el-input v-model="nickname" maxlength="20" placeholder="1-20 个字符" />
      </div>
      <div class="field">
        <label>个性签名</label>
        <el-input
          v-model="bio"
          type="textarea"
          :rows="2"
          maxlength="60"
          placeholder="用一句话介绍自己"
        />
      </div>
      <div class="readonly-row">
        用户名 {{ auth.user.username }} · {{ auth.user.email || '邮箱未公开' }}（不可修改）
      </div>
      <el-button class="logout-btn" text type="danger" @click="emit('logout')">退出登录</el-button>
    </div>

    <template #footer>
      <el-button @click="close">取消</el-button>
      <el-button type="primary" :loading="saving" @click="save">保存</el-button>
    </template>
  </el-dialog>
</template>

<style scoped>
.profile-form { display: flex; flex-direction: column; gap: 16px; }
.avatar-row { display: flex; align-items: center; gap: 12px; }
.upload-btn { position: relative; display: inline-flex; cursor: pointer; }
.upload-btn input {
  position: absolute; inset: 0; opacity: 0; width: 100%; height: 100%; cursor: pointer;
}
.avatar-hint { font-size: 12px; color: var(--wall-ink-soft); }
.field label { display: block; font-size: 13px; color: var(--wall-ink-soft); margin-bottom: 6px; }
.readonly-row {
  font-size: 12px;
  color: var(--wall-ink-soft);
  padding-top: 12px;
  border-top: 1px solid var(--wall-line);
  word-break: break-all;
}
.logout-btn { align-self: flex-start; padding: 0; }
</style>
