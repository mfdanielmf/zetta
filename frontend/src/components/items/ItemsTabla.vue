<script setup lang="ts">
import Checkbox from '@/components/ui/checkbox/Checkbox.vue'
import {
  Table,
  TableBody,
  TableCaption,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table'

defineProps<{
  columnas: string[]
  cargando: boolean
  vacio: boolean
  mensajeVacio: string
  todosSeleccionados: boolean
}>()

const emit = defineEmits<{ seleccionarTodos: [checked: boolean | 'indeterminate'] }>()
</script>

<template>
  <Table>
    <TableCaption v-if="cargando || vacio">
      {{ cargando ? 'Cargando...' : mensajeVacio }}
    </TableCaption>

    <TableHeader class="bg-neutral-100">
      <TableRow>
        <TableHead>
          <Checkbox
            v-if="!vacio"
            class="border-neutral-400"
            :model-value="todosSeleccionados"
            @update:model-value="emit('seleccionarTodos', $event)"
          />
        </TableHead>
        <TableHead v-for="columna in columnas" :key="columna">{{ columna }}</TableHead>
      </TableRow>
    </TableHeader>

    <TableBody v-if="!vacio">
      <slot />
    </TableBody>
  </Table>
</template>
