import React, { useCallback, useEffect } from 'react';
import {
  ReactFlow,
  MiniMap,
  Controls,
  Background,
  BackgroundVariant,
  useNodesState,
  useEdgesState,
  addEdge,
} from '@xyflow/react';
import type { Node, Edge, Connection } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import type { WorkflowStep } from '../../api/workflowDefinitions';
import { CustomNode } from './CustomNode';
import './WorkflowGraphView.css';

interface WorkflowGraphViewProps {
  steps: WorkflowStep[];
  selectedStepId: string | null;
  onSelectStep: (id: string) => void;
  onUpdateSteps: (steps: WorkflowStep[]) => void;
}

const nodeTypes = {
  custom: CustomNode,
};

export const WorkflowGraphView: React.FC<WorkflowGraphViewProps> = ({
  steps,
  selectedStepId,
  onSelectStep,
  onUpdateSteps,
}) => {
  const [nodes, setNodes, onNodesChange] = useNodesState<Node>([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState<Edge>([]);

  // Convertir steps a nodes y edges
  useEffect(() => {
    const newNodes: Node[] = steps.map((step) => ({
      id: step.id,
      type: 'custom',
      data: {
        label: step.nombre || step.id,
        tipo: step.tipo,
        descripcion: step.descripcion,
        selected: step.id === selectedStepId,
        hasIssues: !step.nombre.trim() || (step.siguiente?.length === 0 && step.tipo !== 'decision'),
        onSelect: () => onSelectStep(step.id),
      },
      position: { x: 0, y: 0 },
    }));

    // Posicionar nodos en un layout simple
    newNodes.forEach((node, index) => {
      node.position = {
        x: 200 + (index % 3) * 280,
        y: 100 + Math.floor(index / 3) * 150,
      };
    });

    setNodes(newNodes);

    // Crear edges
    const newEdges: Edge[] = [];
    steps.forEach((step) => {
      if (step.siguiente) {
        step.siguiente.forEach((targetId) => {
          if (steps.some(s => s.id === targetId)) {
            newEdges.push({
              id: `${step.id}-${targetId}`,
              source: step.id,
              target: targetId,
              animated: step.tipo === 'auto',
              style: { stroke: '#94a3b8', strokeWidth: 2 },
            });
          }
        });
      }
    });

    setEdges(newEdges);
  }, [steps, selectedStepId]);

  const onConnect = useCallback(
    (connection: Connection) => {
      // Actualizar el array 'siguiente' del paso origen
      if (connection.source && connection.target) {
        const sourceStep = steps.find(s => s.id === connection.source);
        if (sourceStep) {
          const newSiguiente = [...(sourceStep.siguiente || [])];
          if (!newSiguiente.includes(connection.target)) {
            newSiguiente.push(connection.target);
            const updatedSteps = steps.map(s =>
              s.id === connection.source ? { ...s, siguiente: newSiguiente } : s
            );
            onUpdateSteps(updatedSteps);
          }
        }
      }
      setEdges((eds) => addEdge(connection, eds));
    },
    [steps, onUpdateSteps, setEdges]
  );

  const onEdgeDelete = useCallback(
    (edgesToDelete: Edge[]) => {
      let updatedSteps = [...steps];
      
      edgesToDelete.forEach(edge => {
        const sourceId = edge.source;
        const targetId = edge.target;
        const sourceStep = updatedSteps.find(s => s.id === sourceId);
        
        if (sourceStep) {
          const newSiguiente = (sourceStep.siguiente || []).filter(id => id !== targetId);
          updatedSteps = updatedSteps.map(s =>
            s.id === sourceId ? { ...s, siguiente: newSiguiente } : s
          );
        }
      });
      
      onUpdateSteps(updatedSteps);
    },
    [steps, onUpdateSteps]
  );

  const handleNodeClick = useCallback(
    (_event: React.MouseEvent, node: Node) => {
      onSelectStep(node.id);
    },
    [onSelectStep]
  );

  return (
    <div className="workflow-graph-view">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        onConnect={onConnect}
        onEdgesDelete={onEdgeDelete}
        onNodeClick={handleNodeClick}
        nodeTypes={nodeTypes}
        fitView
        attributionPosition="bottom-right"
        className="dark-theme-flow"
      >
        <MiniMap
          nodeColor={(node) => {
            const tipo = node.data?.tipo as string;
            const colors: Record<string, string> = {
              human: '#3b82f6',
              auto: '#10b981',
              decision: '#f59e0b',
              form: '#8b5cf6',
            };
            return colors[tipo] || '#6b7280';
          }}
          maskColor="rgba(0, 0, 0, 0.5)"
          style={{ background: '#0f172a' }}
        />
        <Controls style={{ background: '#1e293b', border: '1px solid #334155' }} />
        <Background variant={BackgroundVariant.Dots} gap={16} size={1} color="#334155" />
      </ReactFlow>
    </div>
  );
};
