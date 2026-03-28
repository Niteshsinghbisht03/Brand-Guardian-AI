import os
import glob
import logging
from dotenv import load_dotenv
load_dotenv(override=True)

#document loader and splitters
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

#azure components import
from langchain_openai import AzureOpenAIEmbeddings
from langchain_community.vectorstores import AzureSearch

#setup logging 
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s" 
    )

logger = logging.getLogger("indexer")

def index_docs():
    "Reads the PDF's , chunks them ,and uploads the chunks to Azure AI Search"
    
    #define paths,we look for data folder
    current_dir = os.path.dirname(os.path.abspath(__file__))
    data_folder = os.path.join(current_dir,"../../backend/data")
    
    # check the environment variables 
    logger.info("="*60)
    logger.info("Environment Configuration Check: ")
    logger.info(f"AZURE_OPENAI_ENDPOINT : {os.getenv('AZURE_OPENAI_ENDPOINT')}")
    logger.info(f"AZURE_OPENAI_API_VERSION : {os.getenv('AZURE_OPENAI_API_VERSION')}")
    logger.info(f"Embedding Deployment : {os.getenv('AZURE_OPENAI_EMBEDDING_DEPLOYMENT','text-embeddings-3-small')}")
    logger.info(f"AZURE_SEARCH_ENDPOINT : {os.getenv('AZURE_SEARCH_ENDPOINT')} ")
    logger.info(f"AZURE_SEARCH_INDEX_NAME : {os.getenv('AZURE_SEARCH_INDEX_NAME')}")
    logger.info("="*60)
    
    #validate the required environment variables
    required_vars = [
        "AZURE_OPENAI_ENDPOINT",
        "AZURE_OPENAI_API_KEY",
        "AZURE_SEARCH_ENDPOINT",
        "AZURE_SEARCH_API_KEY",
        "AZURE_SEARCH_INDEX_NAME"
    ]
    
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    if missing_vars:
        logger.error(f"Missing required environment variables: {missing_vars}")
        logger.error("Please check your .env file and set the missing environment variables and try again.")
        return 
    
    #initialize the embedding model : turns text into vectors
    try:
        logger.info("Initializing Azure OpenAI Embeddings...")
        embeddings = AzureOpenAIEmbeddings(
            azure_deployment=os.getenv("AZURE_OPENAI_EMBEDDING_DEPLOYMENT","text-embedding-3-small"), 
            azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
            api_key = os.getenv("AZURE_OPENAI_API_KEY"),
            openai_api_version=os.getenv("AZURE_OPENAI_API_VERSION","2024-02-01"),
        )
        logger.info("Embeddings model initialized successfully.")
    except Exception as e:
        logger.error(f"Failed to initialize Azure OpenAI Embeddings: {e}")
        logger.error("Please verify your Azure OpenAI deployment name and endpoints.")
        return
    
    
     #initialize the Azure Search
    try:
        logger.info("Initializing Azure AI Search vector store...")
        embeddings = AzureOpenAIEmbeddings(
            azure_search_endpoint=os.getenv("AZURE_SEARCH_ENDPOINT"), 
            azure_search_key=os.getenv("AZURE_SEARCH_API_KEY"),
            index_name = index_name,
            embeddings_function=embeddings.embed_query
        )
        logger.info(f"Vector Store initialized for index : {index_name}")
    except Exception as e:
        logger.error(f"Failed to initialize Azure Search: {e}")
        logger.error("Please verify your Azure Search API key and endpoints.")
        return
    
    #Find PDF files
    pdf_files = glob.glob(os.path.join(data_folder,"*.pdf"))
    if not pdf_files:
        logger.warning(f"No PDF files found in {data_folder}. Please add PDF documents to the data folder and try again.")
    logger.info(f"Found {len(pdf_files)} PDF files to process : {[os.path.basename(f) for f in pdf_files]}")
        
        
    all_splits = []
    
    # process each pdf
    for pdf_path in pdf_files:
        try:
            logger.info(f"Loading : {os.path.basename(pdf_path)}......")
            #load the document
            loader = PyPDFLoader(pdf_path)
            raw_docs = loader.load()
            
            #split the document into chunks
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000,chunk_overlap=200)
            splits = text_splitter.split_documents(raw_docs)
            for split in splits:
                split.metadata["source"] = os.path.basename(pdf_path)
                
            all_splits.extend(splits)
            
            logger.info(f"Document split into {len(splits)} chunks.")
            
        except Exception as e:
            logger.error(f"Failed to process {pdf_path} : {e}")
    
   
        #upload the chunks to Azure Search
        if all_splits:
            logger.info(f"uploading {len(all_splits)} chunks to Azure AI Search Index'{index_name}'") 
            try:
                #azure search accepts batches automatically via this method
                vector_store.add_documents(documents = all_splits)
                logger.info("="*60)
                logger.info(f"Indexing Complete! Knowledge Base is ready....")
                logger.info(f"Total Chunks Indexed : {len(all_splits)}")
                logger.info("="*60)
            except Exception as e:
                logger.error(f"Failed to upload documents to Azure Search: {e}")
                logger.error("Please verify your Azure Search configuration and try again.")
        else:
            logger.warning("No document were processed.")    

if __name__ == "__main__":
    index_docs()   