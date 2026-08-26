export interface WorkflowTemplate {
  id: string;
  nombre: string;
  descripcion: string;
  icon: string;
  pasos: any[];
}

export const WORKFLOW_TEMPLATES: WorkflowTemplate[] = [
  {
    id: 'compraventa',
    nombre: 'Compraventa de Inmueble',
    descripcion: 'Flujo completo para compraventa de inmuebles',
    icon: '🏠',
    pasos: [
      {
        id: 'inicio',
        nombre: 'Inicio de Trámite',
        descripcion: 'Recepción de la solicitud y documentación inicial',
        tipo: 'human',
        configuracion: {},
        siguiente: ['validacion']
      },
      {
        id: 'validacion',
        nombre: 'Validación de Documentos',
        descripcion: 'Verificar títulos y documentos del inmueble',
        tipo: 'human',
        configuracion: {},
        siguiente: ['decision']
      },
      {
        id: 'decision',
        nombre: 'Decisión de Aprobación',
        tipo: 'decision',
        configuracion: {
          condiciones: [
            {
              label: 'Aprobar',
              expresion: '{documentos_validos} == True',
              siguiente: 'escritura'
            },
            {
              label: 'Rechazar',
              expresion: '{documentos_validos} == False',
              siguiente: 'revision'
            }
          ]
        },
        siguiente: ['escritura']
      },
      {
        id: 'revision',
        nombre: 'Revisión Adicional',
        descripcion: 'Corregir documentación faltante',
        tipo: 'human',
        configuracion: {},
        siguiente: ['validacion']
      },
      {
        id: 'escritura',
        nombre: 'Elaboración de Escritura',
        descripcion: 'Redacción de la escritura pública',
        tipo: 'human',
        configuracion: {},
        siguiente: ['firma']
      },
      {
        id: 'firma',
        nombre: 'Firma de Escritura',
        descripcion: 'Firma ante notario',
        tipo: 'human',
        configuracion: {},
        siguiente: []
      }
    ]
  },
  {
    id: 'sucesion',
    nombre: 'Sucesión',
    descripcion: 'Trámite sucesorio y declaratoria de herederos',
    icon: '👨‍👩‍👧‍👦',
    pasos: [
      {
        id: 'inicio',
        nombre: 'Inicio de Sucesión',
        descripcion: 'Apertura del trámite sucesorio',
        tipo: 'human',
        configuracion: {},
        siguiente: ['edictos']
      },
      {
        id: 'edictos',
        nombre: 'Publicación de Edictos',
        descripcion: 'Publicación de edictos en el diario oficial',
        tipo: 'human',
        configuracion: {},
        siguiente: ['testigos']
      },
      {
        id: 'testigos',
        nombre: 'Presentación de Testigos',
        descripcion: 'Declaración de testigos',
        tipo: 'human',
        configuracion: {},
        siguiente: ['declaratoria']
      },
      {
        id: 'declaratoria',
        nombre: 'Declaratoria de Herederos',
        descripcion: 'Dictamen de declaratoria',
        tipo: 'human',
        configuracion: {},
        siguiente: ['inscripcion']
      },
      {
        id: 'inscripcion',
        nombre: 'Inscripción en Registro',
        descripcion: 'Inscripción de la declaratoria',
        tipo: 'human',
        configuracion: {},
        siguiente: []
      }
    ]
  },
  {
    id: 'poder',
    nombre: 'Poder Notarial',
    descripcion: 'Otorgamiento de poder especial o general',
    icon: '📜',
    pasos: [
      {
        id: 'inicio',
        nombre: 'Solicitud de Poder',
        descripcion: 'Recepción de la solicitud',
        tipo: 'human',
        configuracion: {},
        siguiente: ['identificacion']
      },
      {
        id: 'identificacion',
        nombre: 'Verificación de Identidad',
        descripcion: 'Validación de identidad del otorgante',
        tipo: 'human',
        configuracion: {},
        siguiente: ['redaccion']
      },
      {
        id: 'redaccion',
        nombre: 'Redacción del Poder',
        descripcion: 'Elaboración del documento',
        tipo: 'human',
        configuracion: {},
        siguiente: ['firma']
      },
      {
        id: 'firma',
        nombre: 'Firma del Poder',
        descripcion: 'Firma ante notario',
        tipo: 'human',
        configuracion: {},
        siguiente: []
      }
    ]
  },
  {
    id: 'certificado',
    nombre: 'Certificado Notarial',
    descripcion: 'Certificación de firmas y documentos',
    icon: '✅',
    pasos: [
      {
        id: 'inicio',
        nombre: 'Solicitud de Certificado',
        descripcion: 'Recepción de la solicitud',
        tipo: 'human',
        configuracion: {},
        siguiente: ['verificacion']
      },
      {
        id: 'verificacion',
        nombre: 'Verificación de Documentos',
        descripcion: 'Validación de documentos a certificar',
        tipo: 'human',
        configuracion: {},
        siguiente: ['emision']
      },
      {
        id: 'emision',
        nombre: 'Emisión de Certificado',
        descripcion: 'Entrega del certificado firmado',
        tipo: 'human',
        configuracion: {},
        siguiente: []
      }
    ]
  }
];
