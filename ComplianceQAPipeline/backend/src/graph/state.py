import operator
from typing  import Annotated ,List,Dict,Optional,Any ,TypedDict

# define the schema for a single compliance result
class ComplianceIssue(TypedDict):
    category: str
    description: str
    severity: str
    timestamp:Optional[str]


# define the global graph state
# this defines the state that get passed around in the agentic workflow
class VideoAuditState(TypedDict):
    '''
    Define the data schema for langgraph execution content
    Main container : holds all the information about the audit right
    from the initial url to the final report
    '''
    
    # input parameters
    video_url: str
    video_id: str
    
    #ingestion and extraction data
    local_file_path: Optional[str]
    video_metadata: Dict[str, Any] #{"duration":15,"resolution":"1080p  "}
    transcript: Optional[str]   # Fully extracted speech-to-text
    ocr_text : List[str]   
    
    
    #analysis output
    #store the list of all the violations found by AI
    Compliance_result : Annotated[List[ComplianceIssue], operator.add]
    
    #final deliverables:
    final_status: str
    final_report: str
    
    # system observability
    # errors : API timeout ,system level errors
    # list of system level crashes
    errors : Annotated[List[str], operator.add]

