"""
Main script for running batch evaluation on 50 propositions.
This script processes all propositions and outputs only averaged metrics.
"""

import sys
import logging
from pathlib import Path

# Add the current directory to Python path
sys.path.insert(0, str(Path(__file__).parent))

from batch_evaluator import BatchEvaluator
from config import Config


def setup_logging():
    """Set up logging configuration for batch evaluation."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler("batch_evaluation.log"),
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger('batch_evaluation')


def main():
    """Main function for batch evaluation."""
    logger = setup_logging()
    logger.info("Starting batch evaluation process")
    
    try:
        # Validate configuration
        logger.info("Validating configuration...")
        Config.validate()
        
        # Create batch evaluator
        logger.info("Initializing batch evaluator...")
        batch_evaluator = BatchEvaluator()
        
        # Run batch evaluation and save results
        logger.info("Starting batch evaluation of 50 propositions...")
        output_path = batch_evaluator.run_and_save(
            propositions_file="propositions.json",
            num_agents=5,
            output_file="batch_evaluation_results.json"
        )
        
        logger.info(f"Batch evaluation completed successfully!")
        logger.info(f"Results saved to: {output_path}")
        
        print("\n" + "=" * 60)
        print("BATCH EVALUATION COMPLETED SUCCESSFULLY")
        print("=" * 60)
        print(f"Results file: {output_path}")
        print("This file contains only the averaged scores across all propositions.")
        print("Individual proposition results are not saved to reduce output size.")
        
    except Exception as e:
        logger.error(f"Batch evaluation failed: {e}")
        print(f"\nERROR: Batch evaluation failed - {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()