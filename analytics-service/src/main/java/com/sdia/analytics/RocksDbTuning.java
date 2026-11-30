package com.sdia.analytics;
import java.util.Map;
import org.apache.kafka.streams.state.RocksDBConfigSetter;
import org.rocksdb.*;
/** Keeps native state-store memory modest on a classroom laptop. */
public class RocksDbTuning implements RocksDBConfigSetter {
    private Cache cache;
    @Override public void setConfig(String store, Options options, Map<String,Object> configs) {
        cache = new LRUCache(8L*1024*1024);
        BlockBasedTableConfig table = (BlockBasedTableConfig) options.tableFormatConfig();
        table.setBlockCache(cache);
        options.setWriteBufferSize(4L*1024*1024).setMaxWriteBufferNumber(2);
    }
    @Override public void close(String store, Options options) { if (cache != null) cache.close(); }
}

