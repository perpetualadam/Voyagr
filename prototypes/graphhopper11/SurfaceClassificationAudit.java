import com.graphhopper.reader.ReaderWay;
import com.graphhopper.routing.ev.*;
import com.graphhopper.routing.util.parsers.*;
import com.graphhopper.storage.IntsRef;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.graphhopper.util.Constants;
import java.util.*;

/** In-memory tag parser observations only: no graph, routing, network or source data. */
public class SurfaceClassificationAudit {
 public static void main(String[] args) throws Exception {
  var surface=Surface.create();var roadClass=RoadClass.create();
  var init=new EncodedValue.InitializerConfig();surface.init(init);roadClass.init(init);
  var storage=new ArrayEdgeIntAccess(4);
  var surfaceParser=new OSMSurfaceParser(surface);var classParser=new OSMRoadClassParser(roadClass);
  List<Map<String,String>> tags=new ArrayList<>();List<String> ids=new ArrayList<>();
  ids.add("paved_track");tags.add(Map.of("highway","track","surface","asphalt"));
  ids.add("gravel_primary");tags.add(Map.of("highway","primary","surface","gravel"));
  ids.add("missing_primary");tags.add(Map.of("highway","primary"));
  ids.add("unknown_primary");tags.add(Map.of("highway","primary","surface","not_a_surface"));
  ids.add("mixed_surface");tags.add(Map.of("highway","primary","surface","asphalt;gravel"));
  ids.add("directional_only");tags.add(Map.of("highway","primary","surface:forward","asphalt","surface:backward","gravel"));
  ids.add("base_and_directional_override");tags.add(Map.of("highway","primary","surface","asphalt","surface:backward","gravel"));
  ids.add("conditional_only");tags.add(Map.of("highway","primary","surface:conditional","gravel @ (wet)"));
  ids.add("colon_suffix");tags.add(Map.of("highway","primary","surface","asphalt:lanes"));
  for(String value:List.of("paved","concrete","paving_stones","cobblestone","unpaved","compacted","fine_gravel","ground","dirt","grass","sand","wood","metal","sett","unhewn_cobblestone","earth","pebblestone","grass_paver")) {
   ids.add(value);tags.add(Map.of("highway","residential","surface",value));
  }
  List<Map<String,Object>> rows=new ArrayList<>();
  for(int i=0;i<tags.size();i++) {
   var way=new ReaderWay(i+1);for(var item:tags.get(i).entrySet())way.setTag(item.getKey(),item.getValue());
   classParser.handleWayTags(i,storage,way,new IntsRef(2));surfaceParser.handleWayTags(i,storage,way,new IntsRef(2));
   var rc=roadClass.getEnum(false,i,storage);
   rows.add(Map.of("id",ids.get(i),"tags",tags.get(i),"road_class",rc.name(),
      "surface",surface.getEnum(false,i,storage).name(),"reverse_surface",surface.getEnum(true,i,storage).name(),
      "legacy_proxy_penalized",rc==RoadClass.TRACK || rc==RoadClass.PATH));
  }
  System.out.println("VOYAGR_GH11_SURFACE_AUDIT "+new ObjectMapper().writeValueAsString(Map.of(
   "engine_version",Constants.VERSION,"cases",rows,"routing_executed",false,"graph_imported",false,
   "navigation_allowed",false,"production_migration","NO_GO")));
 }
}
