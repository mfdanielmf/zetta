<script setup lang="ts">
import { InputGroup, InputGroupAddon, InputGroupInput } from '@/components/ui/input-group'
import Spinner from '@/components/ui/spinner/Spinner.vue'
import { SearchIcon } from 'lucide-vue-next'

defineProps<{ cargando: boolean; total: number }>()

const busqueda = defineModel<string>({ required: true })
</script>

<template>
  <InputGroup>
    <InputGroupInput placeholder="Buscar..." v-model="busqueda" id="busqueda" />

    <InputGroupAddon>
      <SearchIcon />
    </InputGroupAddon>

    <InputGroupAddon align="inline-end">
      <Spinner v-if="cargando" />
      <span v-else>{{ total }} {{ total === 1 ? 'resultado' : 'resultados' }}</span>
    </InputGroupAddon>
  </InputGroup>
</template>
