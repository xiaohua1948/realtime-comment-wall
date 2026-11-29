<script setup lang="ts">
import { computed } from 'vue'
import type { Comment } from '../api/types'
import { computeMoodStats } from '../utils/mood'

const props = defineProps<{ comments: Comment[] }>()

const stats = computed(() => computeMoodStats(props.comments))
const segments = computed(() => [
  { key: 'positive', label: '正面', value: stats.value.positive, color: 'var(--wall-positive)' },
  { key: 'neutral', label: '中性', value: stats.value.neutral, color: 'var(--wall-neutral)' },
  { key: 'negative', label: '负面', value: stats.value.negative, color: 'var(--wall-negative)' },
])
</script>

<template>
  <div class="mood-bar" aria-label="情绪概览">
    <div class="mood-track">
      <span
        v-for="seg in segments"
        :key="seg.key"
        class="mood-seg"
        :style="{ width: `${seg.value}%`, background: seg.color }"
        :title="`${seg.label} ${seg.value}%`"
      />
    </div>
    <div class="mood-legend">
      <span v-for="seg in segments" :key="seg.key" class="legend-item">
        <i class="legend-dot" :style="{ background: seg.color }" />
        {{ seg.label }} {{ seg.value }}%
      </span>
      <span class="mood-total">共 {{ stats.total }} 条</span>
    </div>
  </div>
</template>

<style scoped>
.mood-bar {
  display: flex;
  flex-direction: column;
  gap: 5px;
  min-width: 240px;
}
.mood-track {
  display: flex;
  height: 6px;
  border-radius: 999px;
  overflow: hidden;
  background: var(--wall-bg-soft);
}
.mood-seg {
  height: 100%;
  transition: width 0.3s ease;
}
.mood-legend {
  display: flex;
  align-items: center;
  gap: 12px;
  font-size: 10px;
  color: var(--wall-ink-soft);
}
.legend-item { display: inline-flex; align-items: center; gap: 4px; white-space: nowrap; }
.legend-dot { width: 6px; height: 6px; border-radius: 50%; display: inline-block; }
.mood-total { margin-left: auto; white-space: nowrap; }
</style>
