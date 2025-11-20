<template>
  <div class="app-root">
    <router-view />
  </div>
</template>

<script setup></script>

<style>
html,
body,
#app {
  margin: 0;
  padding: 0;
  height: 100%;
}

body {
  background: radial-gradient(
    circle at top,
    #0f172a 0,
    #020617 55%,
    #020617 100%
  );
  color: #e5e7eb;
}

.app-root {
  min-height: 100vh;
}
</style>
