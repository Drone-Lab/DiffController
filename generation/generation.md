# Strategy Generator & Strategy Mutator & genetic algorithm

DiffController keeps generating offspring strategies through the genetic algorithm and filtering them to be added to the Strategy Queue.

Strategy Generator is implemented in **StrategyGenerator.py** .

For the strategy mutate and crossover, we implement them as methods of the **Strategy** class, and Strategy class are also defined in **StrategyGenerator.py**(line 111-552 ). 

DiffController uses genetic algorithm to build the Strategy Queue, the crucial parts of the genetic algorithm are in the **evolve.py**.

## Other Python Files
-   `OpenFlowMessageStruct.py`: Defines specific OpenFlow message formats according to the OpenFlow protocol specification(1.3).
-   `OpenFlowAction.py`: Define the template for the strategy action field, which needs to be filled with the corresponding parameters.
-   `StrategyQueue.py`: Defines the Strategy Queue and queue operations.
-   `OFProxyHandler.py`: Implements communication with OpenFlowProxy, e.g. how to send the strategy to OpenFlowProxy for testing after taking it out of the Strategy Queue.


## Overall Testing Procedure
The overall procedure is shown in the figure.

![testing_procedure](./overall_testing_procedure.png)

1.  The Strategy Generator mainly builds the initial population, and all the strategies in the initial population will be added to the Strategy Queue. 

2.  OpenFlowProxy continuously fetches strategies from the queue for testing until the queue is empty.

3.  The queue is empty and the test for this generation is completed. Strategy Mutator performs mutate and crossover of strategies in the population to generate offspring strategies. 

4.  DiffController filters the offspring strategies according to the Decoder Guider to determine which ones are added to the queue. 

5.  updating the population based on the execution results of the parent generation. 

6.  go back to the step 2 and repeat the procedure.



