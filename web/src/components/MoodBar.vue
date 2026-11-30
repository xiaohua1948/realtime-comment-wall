<script setup lang="ts">
import { computed } from 'vue'
import type { Comment } from '../api/types'
import { computeMoodStats } from '../utils/mood'

const props = defineProps<{ comments: Comment[] }>()

const stats = computed(() => computeMoodStats(props.comments))
// 参考图：白色胶囊外框内嵌分段渐变条，段间留白缝，段内白字「正向60%」
const segments = computed(() => [
  { key: 'positive', label: '正向', value: stats.value.positive, cls: 'seg-positive' },
  { key: 'neutral', label: '中性', value: stats.value.neutral, cls: 'seg-neutral' },
  { key: 'negative', label: '负面', value: stats.value.negative, cls: 'seg-negative' },
].filter((s) => s.value > 0))
</script>

<template>
  <div class="mood-bar" aria-label="情绪占比">
    <div class="mood-frame">
      <div class="mood-track">
        <span
          v-for="seg in segments"
          :key="seg.key"
          class="mood-seg"
          :class="seg.cls"
          :style="{ flexGrow: seg.value }"
        >
          {{ seg.label }}{{ seg.value }}%
        </span>
      </div>
    </div>
  </div>
</template>

<style scoped>
.mood-bar {
  width: min(680px, 78vw);
  min-width: 320px;
}
.mood-frame {
  background: #fff;
  border-radius: 999px;
  padding: 9px 10px;
  box-shadow: 0 3px 14px rgba(31, 45, 61, 0.12);
}
.mood-track {
  display: flex;
  gap: 4px;
  height: 42px;
  border-radius: 999px;
  overflow: hidden;
  background: #f1f1f1;
}
.mood-seg {
  display: flex;
  align-items: center;
  justify-content: center;
  flex-basis: 0;
  min-width: 0;
  color: #fff;
  font-size: 13px;
  font-weight: 500;
  white-space: nowrap;
  overflow: hidden;
  transition: flex-grow 0.35s ease;
}
/* 采样自参考图：绿色 #32c85a→#7de191，灰色 #b4b9be，红色 #ff738f→#fa286e */
.seg-positive {
  background: linear-gradient(90deg, #32c85a 0%, #7de191 100%);
}
.seg-neutral {
  background: #b4b9be;
}
.seg-negative {
  background: linear-gradient(90deg, #ff738f 0%, #fa286e 100%);
  font-size: 12px;
}
</style>
