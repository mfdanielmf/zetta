<template>
  <p>
    Zetta utiliza una cookie propia para recordar tu preferencia de interfaz y usa el almacenamiento
    local del navegador (<code>localStorage</code>) para gestionar la sesión y la navegación por
    carpetas.
  </p>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Qué se guarda y durante cuánto tiempo</h2>
    <dl class="divide-y border-y">
      <div class="grid gap-1 py-4 sm:grid-cols-[10rem_1fr] sm:gap-4">
        <dt class="font-mono text-sm font-medium">sidebar_state</dt>
        <dd>
          Cookie propia. Recuerda durante 7 días si dejaste la barra lateral abierta o cerrada. Se
          guarda al cambiar ese ajuste en la vista de escritorio.
        </dd>
      </div>
      <div class="grid gap-1 py-4 sm:grid-cols-[10rem_1fr] sm:gap-4">
        <dt class="font-mono text-sm font-medium">tokenZetta</dt>
        <dd>
          Almacenamiento local. Guarda el token que acredita tu sesión. El token caduca según la
          configuración del servidor (60 minutos por defecto). El valor se borra al cerrar sesión o
          cuando la API rechaza el token por caducidad o invalidez. El navegador no lo borra por sí
          solo al expirar el token.
        </dd>
      </div>
      <div class="grid gap-1 py-4 sm:grid-cols-[10rem_1fr] sm:gap-4">
        <dt class="font-mono text-sm font-medium">carpeta-activa</dt>
        <dd>
          Almacenamiento local. Guarda los nombres e identificadores de las carpetas de la ruta que
          estás explorando. Se vacía al navegar en Zetta a una página que no muestra el detalle de
          una carpeta. El navegador puede conservarlo entre visitas y no tiene caducidad propia.
        </dd>
      </div>
    </dl>
  </section>

  <section class="space-y-3">
    <h2 class="text-lg font-semibold">Cómo borrar estos datos</h2>
    <p>
      Puedes borrar las cookies y los datos de Zetta desde los ajustes de privacidad de tu
      navegador. Si borras el token, tendrás que iniciar sesión de nuevo. Si borras la cookie, la
      barra lateral vuelve a su estado predeterminado la próxima vez que entres.
    </p>
    <p>
      El almacenamiento descrito tiene fines de autenticación, navegación y personalización de la
      interfaz. Zetta no usa estas entradas para publicidad ni para medir audiencias.
    </p>
  </section>
</template>
