# backend/main.py

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import logging
from hubspot import hubspot_action


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="VectorShift Pipeline API",
    description="Backend API for VectorShift Pipeline Builder",
    version="1.0.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)



class Node(BaseModel):
    id: str
    type: Optional[str] = None
    position: Optional[Dict[str, float]] = None
    data: Optional[Dict[str, Any]] = None


class Edge(BaseModel):
    id: Optional[str] = None
    source: str
    target: str
    sourceHandle: Optional[str] = None
    targetHandle: Optional[str] = None
    type: Optional[str] = None
    animated: Optional[bool] = None


class Pipeline(BaseModel):
    nodes: List[Dict[str, Any]]
    edges: List[Dict[str, Any]]


class PipelineResponse(BaseModel):
    num_nodes: int
    num_edges: int
    is_dag: bool


def is_dag(nodes: List[Dict[str, Any]], edges: List[Dict[str, Any]]) -> bool:
    """
    Check if the graph forms a Directed Acyclic Graph (DAG).
    Uses Depth-First Search (DFS) to detect cycles.
    
    A DAG is a directed graph with no cycles. This is important for pipelines
    because we need to ensure data flows in one direction without loops.
    
    Algorithm:
    1. Build an adjacency list representation of the graph
    2. Use DFS with a recursion stack to detect back edges
    3. A back edge indicates a cycle (not a DAG)
    
    Args:
        nodes: List of node dictionaries containing node information
        edges: List of edge dictionaries containing source and target node IDs
        
    Returns:
        bool: True if the graph is a DAG, False if it contains cycles
    """

    graph = {node['id']: [] for node in nodes}

    for edge in edges:
        source = edge.get('source')
        target = edge.get('target')

        if source and target:
            if source in graph:
                graph[source].append(target)
            else:
                graph[source] = [target]

    # Sets to track visited nodes and nodes in current recursion stack
    visited = set()
    rec_stack = set()

    def has_cycle_dfs(node: str) -> bool:
        """
        Depth-First Search to detect cycles.

        Args:
            node: Current node ID being visited

        Returns:
            bool: True if a cycle is detected, False otherwise
        """
        # Mark current node as visited and add to recursion stack
        visited.add(node)
        rec_stack.add(node)

        # Visit all neighbors
        neighbors = graph.get(node, [])
        for neighbor in neighbors:
            # If neighbor hasn't been visited, recurse on it
            if neighbor not in visited:
                if has_cycle_dfs(neighbor):
                    return True
            # If neighbor is in recursion stack, we found a back edge (cycle)
            elif neighbor in rec_stack:
                logger.warning(f"Cycle detected: {node} -> {neighbor}")
                return True

        # Remove node from recursion stack before backtracking
        rec_stack.remove(node)
        return False

    # Check for cycles starting from each unvisited node
    # This handles disconnected components in the graph
    for node_id in graph.keys():
        if node_id not in visited:
            if has_cycle_dfs(node_id):
                return False

    return True


def validate_pipeline(pipeline: Pipeline) -> Dict[str, Any]:
    """
    Validate and analyze the pipeline structure.
    
    Args:
        pipeline: Pipeline object containing nodes and edges
        
    Returns:
        dict: Analysis results including node count, edge count, and DAG status
    """
    nodes = pipeline.nodes
    edges = pipeline.edges
    
    # Basic validation
    if not isinstance(nodes, list):
        raise ValueError("Nodes must be a list")
    if not isinstance(edges, list):
        raise ValueError("Edges must be a list")
    
    # Count nodes and edges
    num_nodes = len(nodes)
    num_edges = len(edges)
    
    # Check for duplicate node IDs
    node_ids = [node.get('id') for node in nodes if node.get('id')]
    if len(node_ids) != len(set(node_ids)):
        logger.warning("Duplicate node IDs detected")
    
    # Check for invalid edges (edges pointing to non-existent nodes)
    valid_node_ids = set(node_ids)
    invalid_edges = []
    for edge in edges:
        source = edge.get('source')
        target = edge.get('target')
        if source not in valid_node_ids or target not in valid_node_ids:
            invalid_edges.append(edge)
    
    if invalid_edges:
        logger.warning(f"Found {len(invalid_edges)} invalid edges")
    
    # Check if graph is a DAG
    dag_status = is_dag(nodes, edges)
    
    logger.info(f"Pipeline analysis: {num_nodes} nodes, {num_edges} edges, is_dag={dag_status}")
    
    return {
        'num_nodes': num_nodes,
        'num_edges': num_edges,
        'is_dag': dag_status,
        'has_invalid_edges': len(invalid_edges) > 0,
        'invalid_edge_count': len(invalid_edges)
    }


# API Endpoints

@app.get('/')
def read_root():
    """Root endpoint returning API information."""
    return {
        'message': 'VectorShift Pipeline Backend API',
        'version': '1.0.0',
        'status': 'running',
        'endpoints': {
            'health': '/health',
            'parse_pipeline': '/pipelines/parse',
            'docs': '/docs'
        }
    }


@app.get('/health')
def health_check():
    """Health check endpoint."""
    return {
        'status': 'healthy',
        'service': 'vectorshift-pipeline-api',
        'version': '1.0.0'
    }


@app.post('/integrations/hubspot')
async def execute_hubspot_action(
    action: str,
    api_key: str,
    data: Dict[str, Any] = None
):
    """
    Execute a HubSpot action.

    Args:
        action: HubSpot action to perform
        api_key: HubSpot API key
        data: Additional data for the action
    """
    try:
        result = hubspot_action(action, api_key, **(data or {}))
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post('/pipelines/parse', response_model=PipelineResponse)
async def parse_pipeline(pipeline: Pipeline):
    """
    Parse and analyze a pipeline.
    
    This endpoint receives a pipeline definition (nodes and edges) and returns:
    - Number of nodes in the pipeline
    - Number of edges (connections) in the pipeline
    - Whether the pipeline forms a valid Directed Acyclic Graph (DAG)
    
    A valid DAG is required for proper pipeline execution as it ensures:
    - No circular dependencies
    - Clear data flow direction
    - Deterministic execution order
    
    Args:
        pipeline: Pipeline object containing nodes and edges
        
    Returns:
        PipelineResponse: Analysis results
        
    Raises:
        HTTPException: If validation fails
    """
    try:
        logger.info(f"Received pipeline with {len(pipeline.nodes)} nodes and {len(pipeline.edges)} edges")
        
        
        result = validate_pipeline(pipeline)
        
        
        return PipelineResponse(
            num_nodes=result['num_nodes'],
            num_edges=result['num_edges'],
            is_dag=result['is_dag']
        )
        
    except ValueError as ve:
        logger.error(f"Validation error: {str(ve)}")
        raise HTTPException(status_code=400, detail=str(ve))
    
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )


@app.post('/pipelines/validate')
async def validate_pipeline_endpoint(pipeline: Pipeline):
    """
    Extended validation endpoint that returns detailed analysis.
    
    This endpoint provides more detailed information than /parse including:
    - Invalid edges detection
    - Node type distribution
    - Connectivity analysis
    
    Args:
        pipeline: Pipeline object containing nodes and edges
        
    Returns:
        dict: Detailed validation results
    """
    try:
        result = validate_pipeline(pipeline)
        
        # Add additional analysis
        node_types = {}
        for node in pipeline.nodes:
            node_type = node.get('type', 'unknown')
            node_types[node_type] = node_types.get(node_type, 0) + 1
        
        # Find isolated nodes (nodes with no connections)
        connected_nodes = set()
        for edge in pipeline.edges:
            connected_nodes.add(edge.get('source'))
            connected_nodes.add(edge.get('target'))
        
        all_node_ids = {node.get('id') for node in pipeline.nodes}
        isolated_nodes = all_node_ids - connected_nodes
        
        return {
            **result,
            'node_types': node_types,
            'isolated_nodes': list(isolated_nodes),
            'isolated_node_count': len(isolated_nodes),
            'connectivity_ratio': len(connected_nodes) / len(all_node_ids) if all_node_ids else 0
        }
        
    except Exception as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get('/pipelines/example')
def get_example_pipeline():
    """
    Return an example pipeline for testing.
    
    Returns:
        dict: Example pipeline with nodes and edges
    """
    return {
        'nodes': [
            {'id': 'input-1', 'type': 'customInput', 'position': {'x': 100, 'y': 100}},
            {'id': 'llm-1', 'type': 'llm', 'position': {'x': 400, 'y': 100}},
            {'id': 'output-1', 'type': 'customOutput', 'position': {'x': 700, 'y': 100}}
        ],
        'edges': [
            {'source': 'input-1', 'target': 'llm-1'},
            {'source': 'llm-1', 'target': 'output-1'}
        ]
    }



if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )