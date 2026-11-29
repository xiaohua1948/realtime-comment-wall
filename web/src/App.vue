<script setup lang="ts">
const title = '实时评论墙'
</script>

<template>
  <main class="app-shell">
    <h1>{{ title }}</h1>
    <p class="subtitle">工程骨架已就绪，功能将在后续阶段实现。</p>
  </main>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
  color: #2c2c2a;
}
h1 {
  font-size: 28px;
  font-weight: 500;
  margin: 0;
}
.subtitle {
  font-size: 14px;
  color: #5f5e5a;
  margin: 0;
}
</style>
