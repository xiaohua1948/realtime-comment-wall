<script setup lang="ts">
import { computed } from 'vue'
import type { User } from '../api/types'

const props = withDefaults(defineProps<{
  user: User | undefined
  size?: number
}>(), { size: 32 })

const initial = computed(() => (props.user?.nickname || '?').slice(0, 1).toUpperCase())
const color = computed(() => props.user?.color || '#6b7280')
const style = computed(() => ({
  width: `${props.size}px`,
  height: `${props.size}px`,
  fontSize: `${Math.max(11, Math.round(props.size * 0.42))}px`,
  background: color.value,
}))
</script>

<template>
  <span v-if="user?.avatarUrl" class="avatar-img" :style="{ width: `${size}px`, height: `${size}px` }">
    <img :src="user.avatarUrl" :alt="user.nickname" />
  </span>
  <span v-else class="avatar-fallback" :style="style">{{ initial }}</span>
</template>

<style scoped>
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
</style>
