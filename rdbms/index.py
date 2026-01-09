"""
B-tree indexing implementation
"""

import pickle
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path


class BTreeNode:
    """Node in a B-tree"""
    
    def __init__(self, leaf: bool = True):
        self.leaf = leaf
        self.keys = []
        self.values = []  # For leaf nodes: list of row IDs
        self.children = []  # For non-leaf nodes


class BTreeIndex:
    """B-tree index for a column"""
    
    def __init__(self, column_name: str, table_name: str, storage_path: Path, degree: int = 3):
        self.column_name = column_name
        self.table_name = table_name
        self.storage_path = storage_path
        self.degree = degree
        self.root = None
        self.load()
    
    def load(self):
        """Load index from disk"""
        index_file = self.storage_path / f"{self.column_name}.idx"
        if index_file.exists():
            with open(index_file, 'rb') as f:
                data = pickle.load(f)
                self.root = data.get('root')
                self.degree = data.get('degree', 3)
    
    def save(self):
        """Save index to disk"""
        index_file = self.storage_path / f"{self.column_name}.idx"
        with open(index_file, 'wb') as f:
            pickle.dump({
                'root': self.root,
                'degree': self.degree
            }, f)
    
    def insert(self, key: Any, row_id: int):
        """Insert a key-value pair into the index"""
        if self.root is None:
            self.root = BTreeNode(leaf=True)
            self.root.keys = [key]
            self.root.values = [[row_id]]
        else:
            if len(self.root.keys) == (2 * self.degree - 1):
                new_root = BTreeNode(leaf=False)
                new_root.children.append(self.root)
                self._split_child(new_root, 0)
                self.root = new_root
            self._insert_non_full(self.root, key, row_id)
        self.save()
    
    def _insert_non_full(self, node: BTreeNode, key: Any, row_id: int):
        """Insert into a non-full node"""
        i = len(node.keys) - 1
        
        if node.leaf:
            # Insert into leaf node
            while i >= 0 and key < node.keys[i]:
                i -= 1
            
            if i >= 0 and node.keys[i] == key:
                # Key already exists, append row ID
                if row_id not in node.values[i]:
                    node.values[i].append(row_id)
            else:
                # Insert new key
                node.keys.insert(i + 1, key)
                node.values.insert(i + 1, [row_id])
        else:
            # Find child to insert into
            while i >= 0 and key < node.keys[i]:
                i -= 1
            i += 1
            
            # Check if child is full
            if len(node.children[i].keys) == (2 * self.degree - 1):
                self._split_child(node, i)
                if key > node.keys[i]:
                    i += 1
            
            self._insert_non_full(node.children[i], key, row_id)
    
    def _split_child(self, parent: BTreeNode, index: int):
        """Split a full child node"""
        degree = self.degree
        child = parent.children[index]
        new_child = BTreeNode(leaf=child.leaf)
        
        # Move keys and values
        parent.keys.insert(index, child.keys[degree - 1])
        if child.leaf:
            parent.values.insert(index, child.values[degree - 1])
        else:
            parent.values.insert(index, None)
        
        # Split child
        new_child.keys = child.keys[degree:]
        if child.leaf:
            new_child.values = child.values[degree:]
        child.keys = child.keys[:degree - 1]
        if child.leaf:
            child.values = child.values[:degree - 1]
        
        # Split children if not leaf
        if not child.leaf:
            new_child.children = child.children[degree:]
            child.children = child.children[:degree]
        
        parent.children.insert(index + 1, new_child)
    
    def search(self, key: Any) -> List[int]:
        """Search for a key in the index"""
        if self.root is None:
            return []
        
        node = self.root
        while node is not None:
            i = 0
            while i < len(node.keys) and key > node.keys[i]:
                i += 1
            
            if i < len(node.keys) and node.keys[i] == key:
                if node.leaf:
                    return node.values[i]
                else:
                    # For non-leaf, we need to search in children
                    # This is a simplified implementation
                    return []
            
            if node.leaf:
                break
            
            if i < len(node.children):
                node = node.children[i]
            else:
                break
        
        return []
    
    def range_search(self, start: Any, end: Any) -> List[int]:
        """Search for keys in a range"""
        result = []
        if self.root is None:
            return result
        
        self._range_search(self.root, start, end, result)
        return result
    
    def _range_search(self, node: BTreeNode, start: Any, end: Any, result: List[int]):
        """Recursive range search"""
        i = 0
        while i < len(node.keys):
            if node.leaf:
                if start <= node.keys[i] <= end:
                    result.extend(node.values[i])
            else:
                if i > 0 or start <= node.keys[i]:
                    self._range_search(node.children[i], start, end, result)
                
                if start <= node.keys[i] <= end:
                    # Handle non-leaf nodes appropriately
                    pass
            i += 1
        
        if not node.leaf:
            self._range_search(node.children[i], start, end, result)
    
    def delete(self, key: Any, row_id: int):
        """Delete a key-value pair from the index"""
        if self.root is None:
            return
        
        self._delete(self.root, key, row_id)
        
        # If root becomes empty
        if len(self.root.keys) == 0 and not self.root.leaf:
            self.root = self.root.children[0]
        
        self.save()
    
    def _delete(self, node: BTreeNode, key: Any, row_id: int):
        """Delete from a node"""
        i = 0
        while i < len(node.keys) and key > node.keys[i]:
            i += 1
        
        if i < len(node.keys) and node.keys[i] == key:
            if node.leaf:
                # Remove from leaf
                if row_id in node.values[i]:
                    node.values[i].remove(row_id)
                    if not node.values[i]:
                        # No more values for this key
                        del node.keys[i]
                        del node.values[i]
            else:
                # Handle non-leaf deletion (simplified)
                pass
        elif not node.leaf and i < len(node.children):
            # Recurse to child
            self._delete(node.children[i], key, row_id)