<script setup lang="ts">
import DialogEliminarArchivo from '@/components/files/DialogEliminarArchivo.vue'
import DialogEliminarCarpeta from '@/components/folders/DialogEliminarCarpeta.vue'
import ItemAcciones from '@/components/items/ItemAcciones.vue'
import ItemNombre from '@/components/items/ItemNombre.vue'
import ItemsBuscador from '@/components/items/ItemsBuscador.vue'
import ItemsPaginacion from '@/components/items/ItemsPaginacion.vue'
import ItemsTabla from '@/components/items/ItemsTabla.vue'
import DialogEliminarMultiple from '@/components/multiple/DialogEliminarMultiple.vue'
import Button from '@/components/ui/button/Button.vue'
import Checkbox from '@/components/ui/checkbox/Checkbox.vue'
import { DropdownMenuItem } from '@/components/ui/dropdown-menu'
import Spinner from '@/components/ui/spinner/Spinner.vue'
import { TableCell, TableRow } from '@/components/ui/table'
import { useListadoItems } from '@/composables/useListadoItems'
import { useSeleccionItems } from '@/composables/useSeleccionItems'
import { useDeleteFilePermanent, useRestoreFile } from '@/queries/useFilesQuery'
import { useDeleteFolderPermanent, useRestoreFolder } from '@/queries/useFoldersQuery'
import { useGetItemsPapelera } from '@/queries/useItemsQuery'
import { useDeleteMultiplePermanent, useRestoreMultiple } from '@/queries/useMultipleQuery'
import { formatDateService, formatearTamañoService } from '@/services/file.services'
import { useFolderStore } from '@/stores/folder.store'
import { useSelectedStore } from '@/stores/selected.store'
import { RefreshCcw, Trash2 } from 'lucide-vue-next'
import { computed, ref } from 'vue'
import { useRouter } from 'vue-router'
import { toast } from 'vue-sonner'

const router = useRouter()
const folderStore = useFolderStore()
const selectedStore = useSelectedStore()

const eliminarArchivoAbierto = ref<boolean>(false)
const eliminarCarpetaAbierto = ref<boolean>(false)
const eliminarMultipleAbierto = ref<boolean>(false)
const idEliminar = ref<string>('')

const { pagina, limite, busqueda, busquedaDebounced } = useListadoItems()
const { data: dataItems, isLoading: loadingItems } = useGetItemsPapelera(
  pagina,
  limite,
  busquedaDebounced,
)
const { todosSeleccionados, seleccionarTodos, estaSeleccionado, toggleSeleccion } =
  useSeleccionItems(() => dataItems.value?.items)

const { mutateAsync: mutateRestoreFile } = useRestoreFile()
const { mutateAsync: mutateRestoreFolder } = useRestoreFolder()
const {
  mutateAsync: mutateDeleteFilePermanent,
  isPending: pendingDeleteFile,
  isSuccess: successDeleteFile,
} = useDeleteFilePermanent()
const {
  mutateAsync: mutateDeleteFolderPermanent,
  isPending: pendingDeleteFolder,
  isSuccess: successDeleteFolder,
} = useDeleteFolderPermanent()
const {
  mutateAsync: mutateDeleteMultiple,
  isPending: pendingDeleteMultiple,
  isSuccess: successDeleteMultiple,
} = useDeleteMultiplePermanent()
const {
  mutateAsync: mutateRestoreMultiple,
  isPending: pendingRestoreMultiple,
  isSuccess: successRestoreMultiple,
} = useRestoreMultiple()

const noData = computed(() => !dataItems.value || dataItems.value.total < 1)

function handleOpenDialogArchivo(id: string) {
  idEliminar.value = id
  eliminarArchivoAbierto.value = true
}

function handleOpenDialogCarpeta(id: string) {
  idEliminar.value = id
  eliminarCarpetaAbierto.value = true
}

function handleNavigationDetallesCarpeta(idCarpeta: string, nombreCarpeta: string) {
  folderStore.setCarpetaActiva(idCarpeta, nombreCarpeta)

  router.push({ name: 'carpetaPapelera', params: { id: idCarpeta } })
}

async function restaurarArchivo(idArchivo: string) {
  try {
    await mutateRestoreFile(idArchivo)
  } catch {}
}

async function restaurarCarpeta(idCarpeta: string) {
  try {
    await mutateRestoreFolder(idCarpeta)
  } catch {}
}

async function eliminarArchivoPermanente(idArchivo: string) {
  try {
    await mutateDeleteFilePermanent(idArchivo)

    if (successDeleteFile.value) eliminarArchivoAbierto.value = false
  } catch {}
}

async function eliminarCarpetaPermanente(idCarpeta: string) {
  try {
    await mutateDeleteFolderPermanent(idCarpeta)

    if (successDeleteFolder.value) eliminarCarpetaAbierto.value = false
  } catch {}
}

async function eliminarSeleccionPermanente() {
  try {
    if (selectedStore.hayItems) {
      await mutateDeleteMultiple(selectedStore.itemsSeleccionados)

      if (successDeleteMultiple.value) {
        selectedStore.reset()
        eliminarMultipleAbierto.value = false
      }
    } else {
      toast.error('Selecciona items')
    }
  } catch {}
}

async function restaurarSeleccion() {
  try {
    if (selectedStore.hayItems) {
      await mutateRestoreMultiple(selectedStore.itemsSeleccionados)

      if (successRestoreMultiple.value) selectedStore.reset()
    } else {
      toast.error('Selecciona items')
    }
  } catch {}
}
</script>

<template>
  <DialogEliminarArchivo
    v-model:open="eliminarArchivoAbierto"
    @eliminar-permanente="eliminarArchivoPermanente(idEliminar)"
    :pending="pendingDeleteFile"
  />
  <DialogEliminarCarpeta
    v-model:open="eliminarCarpetaAbierto"
    @eliminar-permanente="eliminarCarpetaPermanente(idEliminar)"
    :pending="pendingDeleteFolder"
  />
  <DialogEliminarMultiple
    v-model:open="eliminarMultipleAbierto"
    @eliminar-permanente="eliminarSeleccionPermanente"
    :pending="pendingDeleteMultiple"
  />

  <div class="space-y-2">
    <div class="flex flex-col gap-4 flex-wrap justify-between sm:flex-row">
      <div>
        <ItemsBuscador v-model="busqueda" :cargando="loadingItems" :total="dataItems?.total ?? 0" />
      </div>

      <div class="space-x-4" v-if="selectedStore.hayItems">
        <Button
          variant="outline"
          class="cursor-pointer"
          @click="restaurarSeleccion"
          :disabled="pendingRestoreMultiple"
        >
          <Spinner v-if="pendingRestoreMultiple" />
          <RefreshCcw v-else />
          {{ pendingRestoreMultiple ? 'Restaurando...' : 'Restaurar' }}
        </Button>

        <Button
          class="hover:cursor-pointer bg-red-600 hover:bg-red-700"
          @click="eliminarMultipleAbierto = true"
          :disabled="pendingDeleteMultiple"
        >
          <Spinner v-if="pendingDeleteMultiple" />
          <Trash2 v-else />
          {{ pendingDeleteMultiple ? 'Eliminando...' : 'Eliminar' }}
        </Button>
      </div>
    </div>

    <ItemsTabla
      :columnas="['Nombre', 'Propietario', 'Tamaño', 'Fecha Eliminación', 'Acciones']"
      :cargando="loadingItems"
      :vacio="noData"
      mensaje-vacio="Los archivos y carpetas que mandes a la papelera se mostrarán aquí."
      :todos-seleccionados="todosSeleccionados"
      @seleccionar-todos="seleccionarTodos"
    >
      <TableRow
        v-for="item in dataItems?.items"
        :key="item.id"
        @click="
          item.tipo === 'folder'
            ? handleNavigationDetallesCarpeta(item.id, item.nombre_original)
            : null
        "
        :class="{ 'hover:cursor-pointer': item.tipo === 'folder' }"
      >
        <TableCell class="cursor-default" @click.stop>
          <Checkbox
            class="border-neutral-400"
            :model-value="estaSeleccionado(item)"
            @update:model-value="toggleSeleccion(item)"
          />
        </TableCell>

        <TableCell class="font-medium">
          <ItemNombre :nombre="item.nombre_original" :tipo="item.tipo" />
        </TableCell>

        <TableCell class="font-medium">
          {{ item.nombre_usuario }}
        </TableCell>

        <TableCell class="font-medium">
          {{ item.tipo === 'file' ? formatearTamañoService(item.tamaño_bytes) : '-' }}
        </TableCell>

        <TableCell class="font-medium">
          {{ item.fecha_eliminacion ? formatDateService(item.fecha_eliminacion) : '-' }}
        </TableCell>

        <TableCell>
          <ItemAcciones>
            <DropdownMenuItem
              class="hover:cursor-pointer"
              @click="
                item.tipo === 'folder' ? restaurarCarpeta(item.id) : restaurarArchivo(item.id)
              "
            >
              <RefreshCcw />
              Restaurar
            </DropdownMenuItem>
            <DropdownMenuItem
              class="hover:cursor-pointer"
              @click="
                item.tipo === 'folder'
                  ? handleOpenDialogCarpeta(item.id)
                  : handleOpenDialogArchivo(item.id)
              "
            >
              <Trash2 />
              Eliminar definitivamente
            </DropdownMenuItem>
          </ItemAcciones>
        </TableCell>
      </TableRow>
    </ItemsTabla>
  </div>

  <ItemsPaginacion
    v-model="pagina"
    :total="dataItems?.total ?? 0"
    :limite="dataItems?.limite ?? limite"
  />
</template>
