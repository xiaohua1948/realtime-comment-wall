<script setup lang="ts">
import type { Mode } from '../api/types'

defineProps<{ mode: Mode; organizing: boolean; organized: boolean }>()
const emit = defineEmits<{
  (e: 'change', mode: Mode): void
  (e: 'organize'): void
  (e: 'restore'): void
}>()

// 参考图工具栏：＋ 新增 / ▷ 智能整理 / 手型 拖动（点赞直接点贴纸爱心）
const modes: { key: Mode; label: string; icon: string }[] = [
  { key: 'create', label: '新增贴纸', icon: '＋' },
  { key: 'move', label: '拖动模式', icon: '✥' },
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
    </button>
    <button
      type="button"
      class="tool-btn organize-btn"
      :class="{ active: organized }"
      :disabled="organizing"
      :title="organized ? '按情绪重新整理画布' : '按情绪智能整理画布'"
      @click="emit('organize')"
    >
      <span class="icon">{{ organizing ? '◌' : '▷' }}</span>
    </button>
    <button
      v-if="organized"
      type="button"
      class="tool-btn restore-btn"
      title="还原到原始布局"
      @click="emit('restore')"
    >
      <span class="icon">↩</span>
    </button>
  </div>
</template>

<style scoped>
.toolbar {
  display: inline-flex;
  align-items: center;
  gap: 2px;
  padding: 6px 8px;
  border-radius: 999px;
  background: #fff;
  box-shadow: 0 8px 24px rgba(31, 45, 61, 0.14);
  border: 1px solid var(--wall-line);
}
.tool-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 38px;
  height: 38px;
  border: none;
  border-radius: 50%;
  background: transparent;
  color: #8a9099;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}
.tool-btn:hover { background: var(--wall-bg-soft); color: #4b5563; }
.tool-btn.active {
  background: var(--wall-brand-soft);
  color: var(--wall-brand);
}
.icon { font-size: 19px; line-height: 1; }
.organize-btn { color: #6b7280; }
.organize-btn:hover { background: var(--wall-bg-soft); }
.organize-btn:disabled { opacity: 0.5; cursor: wait; }
.restore-btn { color: var(--wall-brand); }
.restore-btn:hover { background: var(--wall-brand-soft); }
</style>
