import { useEffect, useMemo, useState } from "react";

import {
  getTaxonomy,
  type TaxonomyNode,
} from "../api/recommender";

interface TreeNode extends TaxonomyNode {
  children: TreeNode[];
}

function buildTree(nodes: TaxonomyNode[]): TreeNode[] {
  const map = new Map<string, TreeNode>();

  nodes.forEach((node) => {
    map.set(node.path, {
      ...node,
      children: [],
    });
  });

  const roots: TreeNode[] = [];

  map.forEach((node) => {
    if (!node.parent || node.parent.trim() === "") {
      roots.push(node);
      return;
    }

    const parent = map.get(node.parent);

    if (parent) {
      parent.children.push(node);
    } else {
      roots.push(node);
    }
  });

  return roots;
}

function formatName(name: string) {
  return name.replaceAll("_", " ");
}

function renderNode(node: TreeNode) {
  return (
    <li key={node.path} className="taxonomy-node">
      <div className="taxonomy-node-box">
        <div className="taxonomy-node-title">
          {formatName(node.name)}
        </div>

        <div className="taxonomy-node-path">
          {node.path}
        </div>

        <div className="taxonomy-node-keywords">
          <strong>Keywords:</strong>{" "}
          {node.keywords
            ? node.keywords.replaceAll("_", " ")
            : "No keywords"}
        </div>

        <div className="taxonomy-node-keywords">
          <strong>Level:</strong> {node.level} |{" "}
          <strong>Terms:</strong> {node.num_keywords}
        </div>
      </div>

      {node.children.length > 0 && (
        <ul className="taxonomy-children">
          {node.children.map((child) => renderNode(child))}
        </ul>
      )}
    </li>
  );
}

export default function TaxonomyView() {
  const [nodes, setNodes] = useState<TaxonomyNode[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadTaxonomy();
  }, []);

  const loadTaxonomy = async () => {
    try {
      setLoading(true);

      const data = await getTaxonomy();

      setNodes(data);
    } catch (err) {
      console.error("Failed to load taxonomy:", err);
    } finally {
      setLoading(false);
    }
  };

  const tree = useMemo(() => {
    return buildTree(nodes);
  }, [nodes]);

  if (loading) {
    return (
      <div className="page-container">
        <div className="loading-box">
          Loading taxonomy...
        </div>
      </div>
    );
  }

  if (tree.length === 0) {
    return (
      <div className="page-container">
        <div className="empty-state">
          No taxonomy nodes found.
        </div>
      </div>
    );
  }

  return (
    <div className="page-container">
      <div className="hero-section">
        <h1 className="hero-title">
          Product Taxonomy
        </h1>

        <p className="hero-subtitle">
          Hierarchical product taxonomy generated from product semantics
          and taxonomy discovery. Each node contains representative keywords.
        </p>
      </div>

      <ul className="taxonomy-tree">
        {tree.map((node) => renderNode(node))}
      </ul>
    </div>
  );
}