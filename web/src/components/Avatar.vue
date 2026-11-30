<script setup lang="ts">
import { computed } from 'vue'
import type { User } from '../api/types'

const props = withDefaults(defineProps<{
  user: User | undefined
  size?: number
  online?: boolean
}>(), { size: 32, online: false })

const initial = computed(() => (props.user?.nickname || '?').slice(0, 1).toUpperCase())
const color = computed(() => props.user?.color || '#6b7280')
const style = computed(() => ({
  width: `${props.size}px`,
  height: `${props.size}px`,
  fontSize: `${Math.max(11, Math.round(props.size * 0.42))}px`,
  background: color.value,
}))
const dotSize = computed(() => Math.max(8, Math.round(props.size * 0.28)))
</script>

<template>
  <span class="avatar-holder" :style="{ width: `${size}px`, height: `${size}px` }">
    <span v-if="user?.avatarUrl" class="avatar-img" :style="{ width: `${size}px`, height: `${size}px` }">
      <img :src="user.avatarUrl" :alt="user.nickname" />
    </span>
    <span v-else class="avatar-fallback" :style="style">{{ initial }}</span>
    <i v-if="online" class="online-dot" :style="{ width: `${dotSize}px`, height: `${dotSize}px` }" aria-label="在线" />
  </span>
</template>

<style scoped>
.avatar-holder { position: relative; display: inline-flex; flex-shrink: 0; }
.avatar-img,
.avatar-fallback {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  flex-shrink: 0;
  overflow: hidden;
  color: #fff;
  font-weight: 500;
  line-height: 1;
}
.avatar-img img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
}
.online-dot {
  position: absolute;
  right: -1px;
  bottom: -1px;
  border-radius: 50%;
  background: #35c46a;
  border: 2px solid #fff;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.18);
}
</style>
