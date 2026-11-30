<script setup lang="ts">
import { computed } from 'vue'
import type { Comment } from '../api/types'
import { computeMoodStats } from '../utils/mood'

const props = defineProps<{ comments: Comment[] }>()

const stats = computed(() => computeMoodStats(props.comments))
// 参考图：整条圆角分段进度条，段内显示「情绪 百分比」，绿/灰/红
const segments = computed(() => [
  { key: 'positive', label: '正面', value: stats.value.positive, color: '#3fbd6b' },
  { key: 'neutral', label: '中性', value: stats.value.neutral, color: '#b9bfc9' },
  { key: 'negative', label: '负面', value: stats.value.negative, color: '#ef4f6e' },
])
</script>

<template>
  <div class="mood-bar" aria-label="情绪占比">
    <div class="mood-track">
      <span
        v-for="seg in segments"
        :key="seg.key"
        class="mood-seg"
        :style="{ width: `${seg.value}%`, background: seg.color }"
      >
        <span v-if="seg.value >= 8">{{ seg.label }}{{ seg.value }}%</span>
      </span>
    </div>
  </div>
</template>

<style scoped>
.mood-bar {
  width: 100%;
  max-width: 420px;
  min-width: 240px;
}
.mood-track {
  display: flex;
  height: 24px;
  border-radius: 999px;
  overflow: hidden;
  background: #eef0f3;
  box-shadow: 0 2px 8px rgba(31, 45, 61, 0.08);
}
.mood-seg {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  color: #fff;
  font-size: 11px;
  font-weight: 500;
  white-space: nowrap;
  transition: width 0.35s ease;
}
</style>
