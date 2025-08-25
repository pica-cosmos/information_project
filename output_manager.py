"""
Output management for multi-agent argument generation results.
Handles JSON formatting and file output for persona-based arguments.
"""

import json
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Any, List


class MultiAgentOutputManager:
    """Manages output formatting and file operations for multi-agent results."""
    
    def __init__(self, output_dir: str = "."):
        """
        Initialize output manager.
        
        Args:
            output_dir: Directory for output files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
    
    def format_multi_agent_result(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Format multi-agent result for JSON output.
        
        Args:
            result: Result from MultiAgentArgumentGenerator
            
        Returns:
            Formatted dictionary ready for JSON serialization
        """
        formatted_result = {
            "proposition": result["proposition"],
            "agent_reports": []
        }
        
        # Format each agent's report with minimal information
        for i, agent_result in enumerate(result["agent_arguments"], 1):
            persona = agent_result["persona"]
            
            if agent_result.get("argument"):
                arg = agent_result["argument"]
                
                # Create minimal report with only required fields
                report = {
                    "persona_id": i,
                    "persona_info": {
                        "description": persona.get("description", ""),
                        "original_claim": persona.get("claim", "")
                    },
                    "counterargument_report": {
                        "full_report": arg.get("final_argument", ""),
                        "word_count": arg.get("word_count", 0)
                    }
                }
            else:
                # Handle failed generation with minimal info
                report = {
                    "persona_id": i,
                    "persona_info": {
                        "description": persona.get("description", ""),
                        "original_claim": persona.get("claim", "")
                    },
                    "counterargument_report": None
                }
            
            formatted_result["agent_reports"].append(report)
        
        return formatted_result
    
    def save_to_json(self, result: Dict[str, Any], output_file: str = None, 
                    auto_timestamp: bool = True) -> Path:
        """
        Save multi-agent result to JSON file.
        
        Args:
            result: Multi-agent generation result
            output_file: Optional specific output filename
            auto_timestamp: Whether to add timestamp to filename
            
        Returns:
            Path to the saved file
        """
        formatted_result = self.format_multi_agent_result(result)
        
        if output_file is None:
            # Generate automatic filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_proposition = self._make_safe_filename(result["proposition"])
            output_file = f"multi_agent_arguments_{timestamp}_{safe_proposition}.json"
        elif auto_timestamp and not self._has_timestamp(output_file):
            # Add timestamp to provided filename
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            name, ext = output_file.rsplit('.', 1) if '.' in output_file else (output_file, 'json')
            output_file = f"{name}_{timestamp}.{ext}"
        
        output_path = self.output_dir / output_file
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(formatted_result, f, indent=2, ensure_ascii=False)
        
        return output_path
    
    def save_summary_report(self, result: Dict[str, Any], output_file: str = None) -> Path:
        """
        Save a human-readable summary report.
        
        Args:
            result: Multi-agent generation result
            output_file: Optional output filename
            
        Returns:
            Path to the saved file
        """
        if output_file is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_proposition = self._make_safe_filename(result["proposition"])
            output_file = f"summary_report_{timestamp}_{safe_proposition}.md"
        
        output_path = self.output_dir / output_file
        
        summary_text = self._generate_summary_text(result)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(summary_text)
        
        return output_path
    
    def _generate_summary_text(self, result: Dict[str, Any]) -> str:
        """Generate human-readable summary text."""
        proposition = result["proposition"]
        agents = result["agent_arguments"]
        
        summary = f"# Multi-Agent Counterargument Analysis\n\n"
        summary += f"**Proposition:** {proposition}\n\n"
        summary += f"**Analysis Date:** {result['metadata']['timestamp']}\n"
        summary += f"**Model Used:** {result['metadata']['model']}\n"
        summary += f"**Number of AI Agents:** {result['num_agents']}\n"
        summary += f"**Total Generation Time:** {result['generation_time']:.2f} seconds\n\n"
        
        successful_args = [a for a in agents if a.get("argument")]
        summary += f"**Success Rate:** {len(successful_args)}/{len(agents)} agents generated complete arguments\n\n"
        
        summary += "---\n\n"
        
        for i, agent in enumerate(agents, 1):
            persona = agent['persona']
            summary += f"## Agent {i}: {persona.get('name', 'Unknown')}\n\n"
            summary += f"**Background:** {persona.get('description', 'N/A')}\n\n"
            summary += f"**Original Position:** {persona.get('claim', 'N/A')}\n\n"
            
            if agent.get("argument"):
                arg = agent["argument"]
                summary += f"**Main Counterargument:** {arg.get('claim', 'N/A')}\n\n"
                summary += f"**Key Reasoning:**\n{arg.get('reasoning', 'N/A')}\n\n"
                
                if arg.get('concession'):
                    summary += f"**Concessions:** {arg.get('concession', 'N/A')}\n\n"
                
                summary += f"**Full Report:**\n{arg.get('final_argument', 'N/A')}\n\n"
                summary += f"**Word Count:** {arg.get('word_count', 0)}\n"
                summary += f"**Generation Time:** {agent.get('generation_time', 0):.2f}s\n\n"
            else:
                summary += f"**Status:** Generation failed\n"
                summary += f"**Error:** {agent.get('error', 'Unknown error')}\n\n"
            
            summary += "---\n\n"
        
        # Add statistics
        if successful_args:
            word_counts = [a["argument"].get("word_count", 0) for a in successful_args]
            avg_words = sum(word_counts) / len(word_counts) if word_counts else 0
            
            summary += f"## Summary Statistics\n\n"
            summary += f"- **Average Report Length:** {avg_words:.0f} words\n"
            summary += f"- **Shortest Report:** {min(word_counts) if word_counts else 0} words\n"
            summary += f"- **Longest Report:** {max(word_counts) if word_counts else 0} words\n"
            summary += f"- **Total Words Generated:** {sum(word_counts)} words\n\n"
        
        return summary
    
    def _calculate_average_word_count(self, successful_reports: List[Dict]) -> int:
        """Calculate average word count from successful reports."""
        if not successful_reports:
            return 0
        
        word_counts = []
        for report in successful_reports:
            if report["counterargument_report"]:
                word_counts.append(report["counterargument_report"].get("word_count", 0))
        
        return int(sum(word_counts) / len(word_counts)) if word_counts else 0
    
    def _make_safe_filename(self, text: str, max_length: int = 50) -> str:
        """Create a safe filename from text."""
        # Remove or replace problematic characters
        safe_chars = "".join(c for c in text if c.isalnum() or c in (' ', '-', '_'))
        safe_chars = safe_chars[:max_length].strip()
        return safe_chars.replace(' ', '_') if safe_chars else "proposition"
    
    def _has_timestamp(self, filename: str) -> bool:
        """Check if filename already contains a timestamp pattern."""
        import re
        timestamp_pattern = r'\d{8}_\d{6}'
        return bool(re.search(timestamp_pattern, filename))