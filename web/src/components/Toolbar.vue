<script setup lang="ts">
import type { Mode } from '../api/types'

defineProps<{ mode: Mode }>()
const emit = defineEmits<{ (e: 'change', mode: Mode): void }>()

const modes: { key: Mode; label: string; icon: string }[] = [
  { key: 'create', label: '新增', icon: '＋' },
  { key: 'move', label: '拖动', icon: '✥' },
  { key: 'like', label: '点赞', icon: '♥' },
]
</script>

<template>
  <div class="toolbar" role="toolbar" aria-label="画布操作模式">
    <button
      v-for="item in modes"
      :key="item.key"
      type="button"
      class="tool-btn"
      :class="{ active: mode === item.key }"
      :aria-pressed="mode === item.key"
      :title="item.label"
      @click="emit('change', item.key)"
    >
      <span class="icon">{{ item.icon }}</span>
      <span class="label">{{ item.label }}</span>
    </button>
  </div>
</template>

<style scoped>
.toolbar {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 8px;
  border-radius: 999px;
  background: var(--wall-surface);
  box-shadow: var(--wall-shadow);
  border: 1px solid var(--wall-line);
}
.tool-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  min-width: 76px;
  justify-content: center;
  padding: 10px 14px;
  border: none;
  border-radius: 999px;
  background: transparent;
  color: var(--wall-ink-soft);
  font-size: 13px;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}
.tool-btn:hover { background: var(--wall-bg-soft); }
.tool-btn.active {
  background: var(--wall-brand);
  color: #fff;
  box-shadow: 0 6px 16px rgba(47, 107, 255, 0.3);
}
.icon { font-size: 16px; line-height: 1; }
.label { font-weight: 500; }
@media (max-width: 640px) {
  .tool-btn { min-width: 52px; padding: 10px; }
  .label { display: none; }
}
</style>
