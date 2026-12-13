<template>
  <nav aria-label="Información legal" class="flex flex-wrap gap-x-4 gap-y-2 text-sm">
    <RouterLink
      :to="{ name: 'avisoLegal' }"
      class="text-muted-foreground hover:underline hover:text-black"
      >Aviso legal</RouterLink
    >
    <RouterLink
      :to="{ name: 'privacidad' }"
      class="text-muted-foreground hover:underline hover:text-black"
      >Política de privacidad</RouterLink
    >
    <RouterLink
      :to="{ name: 'cookies' }"
      class="text-muted-foreground hover:underline hover:text-black"
      >Política de cookies</RouterLink
    >
  </nav>
</template>
