export type StepType = 
  | 'paso' 
  | 'formulario' 
  | 'documento' 
  | 'decision' 
  | 'regla' 
  | 'automatizacion' 
  | 'notificacion';

export interface WorkflowField {
  id: string;
  nombre: string;
  tipo: string;
  requerido?: boolean;
}

export interface FormStepConfig {
  campos?: WorkflowField[];
}

export interface DocumentStepConfig {
  formatos_permitidos?: string[];
  max_size_mb?: number;
  requiere_firma?: boolean;
}

export interface NotificationStepConfig {
  canal?: 'email' | 'whatsapp' | 'sms' | 'in_app';
  destinatario?: 'cliente' | 'escribano' | 'otro';
  plantilla_id?: string;
}

export interface WorkflowBranch {
  id: string;
  nombre: string;
  condition: string;
  next_step_id: string;
}

export interface WorkflowStep {
  id: string; // 🔒 Inmutable tras creación
  type: StepType;
  
  nombre: string;
  descripcion?: string;
  
  requerido?: boolean;
  sla_hours?: number;
  
  // Propiedades específicas anidadas
  config?: Record<string, any>;
  
  // Control de flujo lineal o condicional
  next_step_id?: string;
  branches?: WorkflowBranch[];
}

export interface WorkflowDefinition {
  schema_version: number;
  workflow: {
    id: string; // Puede ser el id_arancel o el tipo_tramite normalizado
    nombre: string;
    version: number;
  };
  steps: WorkflowStep[];
}
